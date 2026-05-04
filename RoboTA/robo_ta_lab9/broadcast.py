import json

from .config import (
    AUTO_BROADCAST_COOLDOWN_SECONDS,
    MODEL_CHAT,
    SHARED_STUDENT_THRESHOLD,
    SHARED_WINDOW_SECONDS,
)
from .concepts_lab9 import Concept, CONCEPT_BY_ID
from .openai_client import client
from .robot_io import yero_say
from .state_store import (
    STATE,
    clear_current_broadcast,
    current_broadcast,
    get_robot_state_snapshot,
    set_current_broadcast,
    set_default_patrol_state,
    set_robot_state,
    shared_events,
)
from .nav_client import interrupt_active_patrol, start_patrol, wait_for_patrol_result
from .utils import clip, now_ts, sanitize_ascii

auto_broadcast_cfg = {
    "enabled": True,
    "delay_seconds": 0,
    "last_fire_ts_by_qid": {},
}


def _prune_shared(qid: str, cutoff: float) -> None:
    dq = shared_events[qid]
    while dq and dq[0][0] < cutoff:
        dq.popleft()


def _distinct_students_recent(qid: str, now: float) -> list:
    cutoff = now - SHARED_WINDOW_SECONDS
    _prune_shared(qid, cutoff)
    return sorted({sid for (ts, sid) in shared_events[qid]})


def record_shared_event(qid: str, student_id: str) -> None:
    now = now_ts()
    shared_events[qid].append((now, student_id))
    _prune_shared(qid, now - SHARED_WINDOW_SECONDS)


def can_auto_fire(qid: str) -> bool:
    if not auto_broadcast_cfg.get("enabled", True):
        return False
    now = now_ts()
    last = auto_broadcast_cfg["last_fire_ts_by_qid"].get(qid, 0.0)
    return (now - last) >= AUTO_BROADCAST_COOLDOWN_SECONDS


def mark_auto_fired(qid: str) -> None:
    auto_broadcast_cfg["last_fire_ts_by_qid"][qid] = now_ts()


def generate_auto_broadcast(qid: str, student_ids: list) -> tuple:
    concept = CONCEPT_BY_ID.get(qid)
    if not concept:
        concept = Concept(qid=qid, title=qid, canonical="", paraphrase_seeds=[], completion_keywords=[])

    per_student = []
    for sid in student_ids:
        st = STATE.get(sid, {}).get(qid)
        if not st:
            continue
        last_q = st.last_questions[-1] if st.last_questions else ""
        last_hint = st.history[-1] if st.history else ""
        per_student.append({
            "student": sid,
            "attempts": st.attempts,
            "last_question": clip(sanitize_ascii(last_q), 180),
            "last_hint": clip(sanitize_ascii(last_hint), 180),
        })

    sys_msg = """You are YeRo preparing a whole-class projector announcement for a Java programming lab.
Write a short, friendly broadcast based on a shared difficulty that multiple students have.
Output STRICT JSON only: {"title":"...","message":"...","code_snippet":"..."}

Rules:
- message: 1-2 sentences, plain ASCII.
- Do not give a full solution to an exact assignment.
- If code_snippet is helpful, keep it <= 6 lines, Java, and not a full solution. Otherwise use an empty string.
- Keep title under 60 characters.
"""

    user_msg = (
        f"Shared difficulty detected for {concept.qid} - {concept.title}\n"
        f"Concept description: {concept.canonical}\n\n"
        f"Students currently stuck (summaries):\n{json.dumps(per_student, indent=2)}\n\n"
        "Create a broadcast that addresses the core misconception and tells students what to check next."
    )

    r = client.chat.completions.create(
        model=MODEL_CHAT,
        messages=[{"role": "system", "content": sys_msg}, {"role": "user", "content": user_msg}],
        temperature=0.3,
        max_tokens=260,
    )

    raw = sanitize_ascii(r.choices[0].message.content or "")
    try:
        data = json.loads(raw)
        title = clip(sanitize_ascii(data.get("title") or "Quick reminder"), 60)
        message = clip(sanitize_ascii(data.get("message") or ""), 260)
        code_snippet = sanitize_ascii(data.get("code_snippet") or "")
        if code_snippet:
            code_snippet = "\n".join(code_snippet.splitlines()[:6]).strip()
        return title, message, code_snippet
    except Exception:
        return "Quick reminder", f"Many of you are on {concept.qid}. Re-check the core rule and test again.", ""


def run_broadcast_sequence(nav_result: dict | None = None) -> None:
    if nav_result is None:
        set_robot_state(
            busy=True,
            mode="PATROL",
            current_student=None,
            patrol_student=False,
            patrol_projector=True,
        )

        snap = get_robot_state_snapshot()
        if not start_patrol(student=False, projector=True, location=snap.get("location", "board")):
            set_default_patrol_state()
            return

        nav = wait_for_patrol_result()
        if not nav.get("ok"):
            set_default_patrol_state()
            return
    else:
        nav = nav_result

    set_robot_state(
        busy=True,
        mode="ANNOUNCING",
        current_student=None,
        patrol_student=False,
        patrol_projector=False,
        location=str(nav.get("location", "board")),
    )
    yero_say(current_broadcast["message"], mode="broadcast", wait=True)
    clear_current_broadcast()
    set_robot_state(pending_broadcast=False, location="board")
    set_default_patrol_state()


def request_broadcast_dispatch() -> bool:
    """
    Queue broadcast for the PATROL daemon to handle.
    Returns True because the request is queued rather than run inline.
    """
    snap = get_robot_state_snapshot()

    if snap["mode"] == "PATROL":
        interrupt_active_patrol()

    set_robot_state(pending_broadcast=True)
    set_default_patrol_state()
    return True


def maybe_auto_broadcast(qid: str) -> bool:
    now = now_ts()
    students = _distinct_students_recent(qid, now)
    if len(students) < SHARED_STUDENT_THRESHOLD:
        return False
    if not can_auto_fire(qid):
        return False

    title, message, code_snippet = generate_auto_broadcast(qid, students)
    set_current_broadcast(
        active=True,
        question_id=qid,
        title=title,
        message=message,
        code_snippet=code_snippet,
        ts=now_ts(),
    )

    request_broadcast_dispatch()
    mark_auto_fired(qid)
    return True
