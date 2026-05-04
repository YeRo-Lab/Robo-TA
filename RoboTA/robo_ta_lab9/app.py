from flask import Flask, jsonify, render_template_string, request, send_file
import threading
import time
import traceback

from .broadcast import auto_broadcast_cfg, maybe_auto_broadcast, request_broadcast_dispatch, run_broadcast_sequence
from .config import DEBUG, EVAL_AGG_PATH, HOST, PORT, STUDENTS
from .concepts_lab9 import CONCEPTS, CONCEPT_IDS
from .metrics import METRICS_PATH, ensure_csv_header, write_evaluation_csv
from .state_store import STATE, clear_current_broadcast, get_current_broadcast, get_robot_state_snapshot, set_current_broadcast, set_default_patrol_state, set_robot_state
from .ta_engine import process_ta_request, run_speech_interaction
from .nav_client import has_active_patrol, start_patrol, wait_for_patrol_result
from .utils import now_ts, sanitize_ascii
from .web_views import INDEX_HTML, INSTRUCTOR_HTML, PROJECTOR_HTML



_patrol_thread = None
_patrol_thread_lock = threading.Lock()

def _patrol_daemon() -> None:
    while True:
        try:
            snap = get_robot_state_snapshot()
            if (
                snap.get("mode") == "PATROL"
                and not snap.get("busy", False)
                and not has_active_patrol()
            ):
                # If not physically at the board, first return to board and update shared state.
                if snap.get("location", "board") != "board":
                    set_robot_state(busy=True)
                    started = start_patrol(
                        student=False,
                        projector=True,
                        location=snap.get("location", "board"),
                    )
                    if not started:
                        set_default_patrol_state()
                        time.sleep(0.5)
                        continue

                    nav = wait_for_patrol_result()
                    if not nav.get("ok"):
                        print("[PATROL] return-to-board failed:", nav, flush=True)
                        set_default_patrol_state()
                        time.sleep(0.5)
                        continue

                    set_robot_state(location=str(nav.get("location", "board")))

                    # If a broadcast is pending, announce now that we are back at the board.
                    if get_robot_state_snapshot().get("pending_broadcast"):
                        run_broadcast_sequence(nav_result=nav)
                    else:
                        set_default_patrol_state()
                    continue

                student = bool(snap.get("patrol_student", False))
                projector = bool(snap.get("patrol_projector", False))
                if student == projector:
                    time.sleep(0.25)
                    continue

                set_robot_state(busy=True)
                started = start_patrol(
                    student=student,
                    projector=projector,
                    location=snap.get("location", "board"),
                )
                if not started:
                    set_default_patrol_state()
                    time.sleep(0.5)
                    continue

                nav = wait_for_patrol_result()
                if not nav.get("ok"):
                    print("[PATROL] nav failed:", nav, flush=True)
                    set_default_patrol_state()
                    time.sleep(0.5)
                    continue

                set_robot_state(location=str(nav.get("location", snap.get("location", "board"))))

                if student:
                    # A student patrol now performs one sweep per invocation.
                    # If no hand was latched, hand control back to PATROL so the
                    # daemon can either honor a queued broadcast or begin the next sweep.
                    if nav.get("signal") == "sweep-complete" or not nav.get("latched_student"):
                        if get_robot_state_snapshot().get("pending_broadcast"):
                            set_robot_state(
                                busy=False,
                                mode="PATROL",
                                current_student=None,
                                patrol_student=False,
                                patrol_projector=True,
                                location="board",
                            )
                        else:
                            set_default_patrol_state()
                        time.sleep(0.05)
                        continue

                    run_speech_interaction(None, student_id=str(nav.get("student_id", "Student 1")), nav_result=nav)
                else:
                    run_broadcast_sequence(nav_result=nav)
                continue
        except Exception:
            traceback.print_exc()
            set_default_patrol_state()
        time.sleep(0.25)


def _ensure_patrol_thread() -> None:
    global _patrol_thread
    with _patrol_thread_lock:
        if _patrol_thread is not None and _patrol_thread.is_alive():
            return
        _patrol_thread = threading.Thread(target=_patrol_daemon, name="robo_ta_patrol_daemon", daemon=True)
        _patrol_thread.start()

app = Flask(__name__)

@app.route("/", methods=["GET"])
def index():
    return render_template_string(INDEX_HTML)

@app.route("/instructor", methods=["GET"])
def instructor():
    grid = {s: {} for s in STUDENTS}
    totals = {qid: 0 for qid in CONCEPT_IDS}

    for s in STUDENTS:
        for qid in CONCEPT_IDS:
            st = STATE[s][qid]
            totals[qid] += st.attempts
            if st.completed:
                grid[s][qid] = {"cls": "ok", "txt": f"done ({st.attempts})"}
            elif st.attempts == 0:
                grid[s][qid] = {"cls": "none", "txt": "-"}
            else:
                cls = "stuck" if st.attempts >= 2 else "none"
                grid[s][qid] = {"cls": cls, "txt": f"try {st.attempts}"}

    hot_sorted = sorted(totals.items(), key=lambda x: x[1], reverse=True)
    hot_sorted = [(qid, cnt) for (qid, cnt) in hot_sorted if cnt > 0][:5]

    return render_template_string(INSTRUCTOR_HTML, students=STUDENTS, concepts=CONCEPTS, grid=grid, hot=hot_sorted)

@app.route("/download_metrics", methods=["GET"])
def download_metrics():
    ensure_csv_header()
    return send_file(METRICS_PATH, as_attachment=True, download_name="metrics.csv")

@app.route("/download_evaluation_csv", methods=["GET"])
def download_evaluation_csv():
    try:
        write_evaluation_csv(EVAL_AGG_PATH)
        return send_file(EVAL_AGG_PATH, as_attachment=True, download_name="evaluation_aggregated.csv")
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/projector", methods=["GET"])
def projector():
    return render_template_string(PROJECTOR_HTML)

@app.route("/broadcast/status", methods=["GET"])
def broadcast_status():
    return jsonify(get_current_broadcast())

@app.route("/robot/status", methods=["GET"])
def robot_status():
    return jsonify(get_robot_state_snapshot())

@app.route("/broadcast", methods=["POST"])
def broadcast():
    data = request.get_json() or {}
    qid = (data.get("question_id") or "").strip()
    title = sanitize_ascii((data.get("title") or "").strip())
    message = sanitize_ascii((data.get("message") or "").strip())
    code_snippet = sanitize_ascii((data.get("code_snippet") or "").rstrip())

    if not message:
        return jsonify({"error": "No message provided."}), 400

    if qid:
        label = next((c.title for c in CONCEPTS if c.qid == qid), "")
        set_current_broadcast(
            active=True,
            question_id=qid,
            title=title or (qid + (" - " + label if label else "")),
            message=message,
            code_snippet=code_snippet,
            ts=now_ts(),
        )
    else:
        set_current_broadcast(
            active=True,
            question_id="",
            title=title or "Class Note",
            message=message,
            code_snippet=code_snippet,
            ts=now_ts(),
        )

    queued = request_broadcast_dispatch()
    return jsonify({"ok": True, "queued": queued})

@app.route("/broadcast/clear", methods=["POST"])
def broadcast_clear():
    clear_current_broadcast()
    set_robot_state(pending_broadcast=False)
    set_default_patrol_state()
    return jsonify({"ok": True})

@app.route("/auto_broadcast/config", methods=["GET", "POST"])
def auto_broadcast_config():
    if request.method == "GET":
        return jsonify({
            "enabled": bool(auto_broadcast_cfg.get("enabled", True)),
            "delay_seconds": int(auto_broadcast_cfg.get("delay_seconds", 0)),
        })

    data = request.get_json() or {}
    enabled = bool(data.get("enabled", True))
    delay = int(data.get("delay_seconds") or 0)
    delay = max(0, min(60, delay))
    auto_broadcast_cfg["enabled"] = enabled
    auto_broadcast_cfg["delay_seconds"] = delay
    return jsonify({"ok": True})

@app.route("/submit", methods=["POST"])
def submit():
    try:
        data = request.get_json() or {}
        student_id = (data.get("student_id") or "").strip()
        question_text = (data.get("question_text") or "").strip()
        code = (data.get("code") or "").strip()

        result = process_ta_request(student_id, question_text, code, source="webui")
        maybe_auto_broadcast(result["question_id"])
        return jsonify(result)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/speech_capture_submit", methods=["POST"])
def speech_capture_submit():
    try:
        data = request.get_json() or {}
        student_id = (data.get("student_id") or "").strip() or None
        result = run_speech_interaction(None, student_id=student_id)
        return jsonify(result)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/speech_submit", methods=["POST"])
def speech_submit():
    try:
        data = request.get_json() or {}
        transcript = sanitize_ascii((data.get("transcript") or "").strip())
        student_id = (data.get("student_id") or "").strip() or None
        if not transcript:
            return jsonify({"error": "No transcript provided."}), 400

        result = run_speech_interaction(transcript, student_id=student_id)
        return jsonify(result)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

def run() -> None:
    ensure_csv_header()
    set_default_patrol_state()
    print(f"[startup] Serving on http://{HOST}:{PORT}")
    _ensure_patrol_thread()
    app.run(host=HOST, port=PORT, debug=DEBUG, use_reloader=False)
