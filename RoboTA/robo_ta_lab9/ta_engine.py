import json
import re
import traceback
from typing import Dict, List, Tuple

from .broadcast import record_shared_event
from .config import (
    ATTEMPT_CODE_SNIPPET_AT,
    COMPLETION_JUDGE_AFTER_ATTEMPT,
    MAX_HINT_CHARS,
    MODEL_CHAT,
    MODEL_EMBED,
    SIM_GAP_THRESHOLD,
    SIM_THRESHOLD,
    STUDENTS,
)
from .concepts_lab9 import CONCEPTS, CONCEPT_BY_ID, CONCEPT_IDS, Concept
from .metrics import log_row
from .nav_client import start_patrol, wait_for_patrol_result
from .openai_client import client
from .pepper_http_mic import get_pepper_http_transcript
from .robot_io import reset_eye_leds, set_eye_leds, yero_say
from .state_store import STATE, get_robot_state_snapshot, set_default_patrol_state, set_robot_state
from .utils import clip, cosine_sim, ms_since, now_ts, sanitize_ascii


def build_concept_text(c: Concept) -> str:
    return c.canonical + "\n" + "\n".join(c.paraphrase_seeds)


def embed_text(text: str) -> List[float]:
    resp = client.embeddings.create(model=MODEL_EMBED, input=text)
    return resp.data[0].embedding


print("[startup] Building embeddings for canonical concepts...")
_CONCEPT_EMB: Dict[str, List[float]] = {}
for c in CONCEPTS:
    _CONCEPT_EMB[c.qid] = embed_text(build_concept_text(c))
print("[startup] Embeddings ready.")


def detect_question_id(student_text: str) -> Tuple[str, str, float]:
    text = sanitize_ascii(student_text)
    emb = embed_text(text)

    scored = []
    for qid, cemb in _CONCEPT_EMB.items():
        if qid == "Q0":
            continue
        scored.append((qid, cosine_sim(emb, cemb)))
    scored.sort(key=lambda x: x[1], reverse=True)

    best_qid, best_sim = scored[0]
    second_sim = scored[1][1] if len(scored) > 1 else 0.0
    gap = best_sim - second_sim

    if best_sim >= SIM_THRESHOLD and gap >= SIM_GAP_THRESHOLD:
        return best_qid, "embed", float(best_sim)

    sys_msg = (
        "You are a classifier. Output STRICT JSON only.\n"
        "Pick the best matching question_id for the student's message.\n"
        f"Allowed question_id values: {', '.join(CONCEPT_IDS)}.\n"
        "If the student's question does not clearly fit any specific preset concept, return Q0.\n"
        'Return JSON: {"question_id":"Q0"}\n'
        "Do not include any other keys or extra text."
    )
    user_msg = (
        "Student message:\n" + text + "\n\nConcept list:\n" +
        "\n".join([f"{c.qid}: {c.canonical}" for c in CONCEPTS])
    )

    r = client.chat.completions.create(
        model=MODEL_CHAT,
        messages=[{"role": "system", "content": sys_msg}, {"role": "user", "content": user_msg}],
        temperature=0.0,
        max_tokens=40,
    )
    raw = sanitize_ascii(r.choices[0].message.content or "")
    try:
        data = json.loads(raw)
        qid = (data.get("question_id") or "").strip()
        if qid not in CONCEPT_IDS:
            qid = "Q0"
        return qid, "llm", -1.0
    except Exception:
        return "Q0", "llm", -1.0


def completion_heuristic(student_text: str, concept: Concept) -> bool:
    t = sanitize_ascii(student_text).lower()
    if re.search(r"\b(so|so that means|that means|i see|got it|oh)\b", t):
        return True
    hits = 0
    for kw in concept.completion_keywords:
        if kw.lower() in t:
            hits += 1
    return hits >= 2


def judge_completion_llm(student_text: str, concept: Concept):
    sys_msg = (
        "You are a strict completion judge for a programming concept question.\n"
        "Decide if the student message demonstrates correct conceptual understanding.\n"
        'Output STRICT JSON only:\n{"completed": true/false, "confidence": 0.0-1.0, "why": "short"}\n'
        "Use plain ASCII. Keep 'why' under 120 chars."
    )
    user_msg = (
        f"Concept: {concept.qid} - {concept.title}\n"
        f"Concept description: {concept.canonical}\n\n"
        f"Student message:\n{sanitize_ascii(student_text)}\n\n"
        "Does the student demonstrate understanding (not just confusion)?"
    )
    r = client.chat.completions.create(
        model=MODEL_CHAT,
        messages=[{"role": "system", "content": sys_msg}, {"role": "user", "content": user_msg}],
        temperature=0.0,
        max_tokens=120,
    )
    raw = sanitize_ascii(r.choices[0].message.content or "")
    usage = {
        "prompt_tokens": getattr(r.usage, "prompt_tokens", 0) if r.usage else 0,
        "completion_tokens": getattr(r.usage, "completion_tokens", 0) if r.usage else 0,
        "total_tokens": getattr(r.usage, "total_tokens", 0) if r.usage else 0,
    }
    try:
        data = json.loads(raw)
        completed = bool(data.get("completed"))
        conf = float(data.get("confidence") or 0.0)
        why = sanitize_ascii(str(data.get("why") or ""))[:120]
        conf = max(0.0, min(1.0, conf))
        return completed, conf, why, usage
    except Exception:
        return False, 0.0, "parse_failed", usage


def generate_help(student_question: str, student_code: str, concept: Concept, attempt: int, prior_hints: List[str]):
    allow_snippet = attempt >= ATTEMPT_CODE_SNIPPET_AT
    is_catchall = (concept.qid == "Q0")

    policy = [
        "You are YeRo, a friendly teaching assistant robot.",
        "The lab language is Java.",
        "Keep the answer short: 1-2 sentences.",
        "Do NOT give a full solution to the student's exact lab task.",
        "Be progressively more helpful on later attempts, and do not repeat prior hints.",
        "Use plain ASCII only.",
    ]
    if is_catchall:
        policy.append(
            "This question does not clearly match a preset concept, so answer the student's actual question more directly and naturally, but still do not give a full solution."
        )
    if allow_snippet:
        policy.append(
            "You MAY include a short Java code fragment (max 6 lines) that illustrates the pattern, but it must not be a full solution for the exact assignment."
        )
    else:
        policy.append(
            "Do NOT include any code blocks or multi-line code. If needed, use tiny inline code like i++ or condition checks."
        )

    prior = ""
    if prior_hints:
        prior = "\n".join([f"- {sanitize_ascii(h)}" for h in prior_hints[-3:]])

    user_msg = (
        f"Concept ID: {concept.qid}\n"
        f"Concept: {concept.title}\n"
        f"Concept description: {concept.canonical}\n"
        f"Attempt number for this student on this concept: {attempt}\n\n"
        f"Student question:\n{sanitize_ascii(student_question)}\n\n"
        f"Relevant Java snippet (may be empty):\n{sanitize_ascii(student_code)}\n\n"
        f"Prior hints already given to this student for this concept:\n{prior if prior else '(none)'}\n\n"
        "Now give the next best hint."
    )
    r = client.chat.completions.create(
        model=MODEL_CHAT,
        messages=[{"role": "system", "content": "\n".join(policy)}, {"role": "user", "content": user_msg}],
        temperature=0.4,
        max_tokens=220 if allow_snippet else 120,
    )
    reply = sanitize_ascii(r.choices[0].message.content or "")
    reply = clip(reply, MAX_HINT_CHARS)
    usage = {
        "prompt_tokens": getattr(r.usage, "prompt_tokens", 0) if r.usage else 0,
        "completion_tokens": getattr(r.usage, "completion_tokens", 0) if r.usage else 0,
        "total_tokens": getattr(r.usage, "total_tokens", 0) if r.usage else 0,
    }
    return reply, usage


def completion_ack(concept: Concept) -> str:
    if concept.qid == "Q5":
        return "Yes - in Java, '=' assigns a value and '==' compares (primitives or references). For Strings, use .equals() to compare contents."
    return "Yes - that's the right idea. Good catch; apply that rule in your Java code and re-test."


def process_ta_request(student_id: str, question_text: str, code: str, source: str) -> dict:
    t0 = now_ts()

    if student_id not in STUDENTS:
        raise ValueError("Invalid student_id.")
    if not question_text and not code:
        raise ValueError("Please enter a question (and optionally code).")

    combined = question_text
    if code:
        combined += "\n\nJava snippet:\n" + code

    qid, method, sim = detect_question_id(combined)
    concept = CONCEPT_BY_ID[qid]
    st = STATE[student_id][qid]

    if question_text:
        st.last_questions.append(question_text)
        st.last_questions = st.last_questions[-3:]
    if code:
        st.last_codes.append(code)
        st.last_codes = st.last_codes[-3:]

    record_shared_event(qid, student_id)

    if st.first_seen_ts == 0:
        st.first_seen_ts = now_ts()

    st.attempts += 1
    attempt = st.attempts

    completed = False
    completion_conf = 0.0
    judge_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
    response_type = "hint"

    if not code and (attempt >= COMPLETION_JUDGE_AFTER_ATTEMPT or completion_heuristic(question_text, concept)):
        completed, completion_conf, _, judge_usage = judge_completion_llm(question_text, concept)
        st.last_completion_conf = completion_conf

    if completed:
        reply = completion_ack(concept)
        st.completed = True
        st.completed_ts = now_ts()
        response_type = "completion_ack"
        usage = judge_usage
    else:
        reply, usage = generate_help(question_text, code, concept, attempt, st.history)
        st.history.append(reply)

    included_code_fragment = 1 if (attempt >= ATTEMPT_CODE_SNIPPET_AT and "\n" in reply and "class " not in reply.lower()) else 0
    latency = ms_since(t0)

    log_row({
        "ts_iso": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
        "student_id": student_id,
        "question_id": qid,
        "detected_method": method,
        "detected_similarity": sim,
        "attempt_number": attempt,
        "completed": int(completed),
        "completion_confidence": round(completion_conf, 4),
        "response_type": response_type,
        "latency_ms": latency,
        "model": MODEL_CHAT,
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "total_tokens": usage.get("total_tokens", 0),
        "included_code_fragment": included_code_fragment,
        "student_question_text": sanitize_ascii(question_text),
        "student_code_snippet": sanitize_ascii(code),
        "assistant_reply": sanitize_ascii(reply),
        "input_source": source,
    })

    return {
        "reply": reply,
        "question_id": qid,
        "attempt_number": attempt,
        "completed": completed,
        "latency_ms": latency,
    }


def run_speech_interaction(transcript: str | None = None, student_id: str | None = None, nav_result: dict | None = None) -> dict:
    snap = get_robot_state_snapshot()
    if nav_result is None and snap["busy"]:
        return {"ok": False, "error": "Robot is busy."}

    if nav_result is None:
        set_robot_state(
            busy=True,
            mode="PATROL",
            current_student=None,
            patrol_student=True,
            patrol_projector=False,
        )

        if not start_patrol(student=True, projector=False, student_id=student_id, location=snap.get("location", "board")):
            set_default_patrol_state()
            return {"ok": False, "error": "Unable to start patrol."}

        nav = wait_for_patrol_result()
        if not nav.get("ok"):
            set_default_patrol_state()
            return {"ok": False, "error": nav.get("error", "Patrol failed.")}
    else:
        nav = nav_result

    student_id = str(nav.get("student_id", "Student 1"))
    if student_id == "0":
        set_default_patrol_state()
        return {"ok": False, "error": "Student patrol reached projector unexpectedly."}

    if student_id not in STUDENTS:
        student_id = "Student 1"

    set_robot_state(
        mode="STUDENT_SPEECH",
        current_student=student_id,
        patrol_student=False,
        patrol_projector=False,
        location=str(nav.get("location", "board")),
    )

    try:
        speech_text = sanitize_ascii((transcript or '').strip())
        if not speech_text:
            yero_say("Hello, how can I help?", mode="individual", wait=True)
            speech_text = sanitize_ascii(
                get_pepper_http_transcript(
                    on_listening_start=lambda: set_eye_leds("blue"),
                    on_processing_start=lambda: set_eye_leds("green"),
                ).strip()
            )
        else:
            set_eye_leds("green")
        if not speech_text:
            yero_say("I did not catch that clearly. Please try again.", mode="individual", wait=True)
            out = {"ok": False, "error": "No transcript captured.", "student_id": student_id}
        else:
            result = process_ta_request(student_id, speech_text, "", source="speech")
            yero_say(result["reply"], mode="individual", wait=True)
            out = {"ok": True, **result, "student_id": student_id, "transcript": speech_text}
    except Exception as e:
        traceback.print_exc()
        out = {"ok": False, "error": str(e), "student_id": student_id}
    finally:
        reset_eye_leds()
        # Always hand control back to PATROL. If a broadcast is pending,
        # PATROL will first return to the board (if needed) and then announce.
        set_default_patrol_state()

    return out
