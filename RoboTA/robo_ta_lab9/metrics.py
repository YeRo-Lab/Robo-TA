import csv
import time
from pathlib import Path

from .config import ATTEMPT_CODE_SNIPPET_AT, METRICS_PATH, EVAL_AGG_PATH, SHARED_WINDOW_SECONDS, SHARED_STUDENT_THRESHOLD
from .concepts_lab9 import CONCEPT_BY_ID, CONCEPT_IDS
from .state_store import STATE
from .utils import sanitize_ascii

CSV_FIELDS = [
    "ts_iso",
    "student_id",
    "question_id",
    "detected_method",
    "detected_similarity",
    "attempt_number",
    "completed",
    "completion_confidence",
    "response_type",
    "latency_ms",
    "model",
    "prompt_tokens",
    "completion_tokens",
    "total_tokens",
    "included_code_fragment",
    "student_question_text",
    "student_code_snippet",
    "assistant_reply",
    "input_source",
]

def ensure_csv_header():
    if METRICS_PATH.exists():
        return
    with METRICS_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        w.writeheader()

def log_row(row: dict):
    ensure_csv_header()
    with METRICS_PATH.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        w.writerow(row)

def _parse_ts_iso(ts_iso: str) -> float:
    try:
        return time.mktime(time.strptime(ts_iso, "%Y-%m-%d %H:%M:%S"))
    except Exception:
        return 0.0

def _intent_category(student_question_text: str) -> str:
    t = (student_question_text or "").strip().lower()
    if "how do i" in t or "how to" in t:
        return "P"
    if "what does" in t or "difference" in t or "mean" in t:
        return "C"
    return "D"

def _hint_first_compliance(row: dict) -> int:
    reply = (row.get("assistant_reply") or "").strip().lower()
    attempt = int(row.get("attempt_number") or 0)
    included_code = str(row.get("included_code_fragment") or "0") == "1"

    if (row.get("response_type") or "") == "completion_ack":
        return 1

    if included_code and attempt > 0 and attempt < ATTEMPT_CODE_SNIPPET_AT:
        return 0

    full_solution_markers = ["public class", "class ", "static void main", "for (", "while (", "if (", "return "]
    if attempt > 0 and attempt < ATTEMPT_CODE_SNIPPET_AT:
        if any(m in reply for m in full_solution_markers) and len(reply) > 200:
            return 0
    return 1

def _compute_shared_difficulty_events(rows: list, window_seconds: int = SHARED_WINDOW_SECONDS, distinct_students_threshold: int = SHARED_STUDENT_THRESHOLD):
    from collections import deque
    indexed = []
    for i, r in enumerate(rows):
        ts = _parse_ts_iso(r.get("ts_iso", ""))
        indexed.append((ts, i, r))
    indexed.sort(key=lambda x: x[0])

    event_id_by_idx = {}
    event_counter = 0
    windows = {qid: deque() for qid in CONCEPT_IDS}

    for ts, i, r in indexed:
        qid = r.get("question_id") or ""
        if qid not in windows:
            continue
        dq = windows[qid]
        cutoff = ts - window_seconds
        while dq and dq[0][0] < cutoff:
            dq.popleft()

        student = r.get("student_id") or ""
        dq.append((ts, i, student))

        distinct = {x[2] for x in dq if x[2]}
        if len(distinct) >= distinct_students_threshold:
            if not any((x[1] in event_id_by_idx) for x in dq):
                event_counter += 1
                for _, j, _ in dq:
                    event_id_by_idx[j] = event_counter

    return event_id_by_idx, event_counter

def build_evaluation_rows() -> list:
    ensure_csv_header()
    if not METRICS_PATH.exists():
        return []

    with METRICS_PATH.open("r", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    event_id_by_idx, total_events = _compute_shared_difficulty_events(rows)
    agg = {}

    for idx, r in enumerate(rows):
        student = r.get("student_id") or ""
        qid = r.get("question_id") or ""
        if not student or not qid:
            continue

        key = (student, qid)
        if key not in agg:
            agg[key] = {
                "student_id": student,
                "question_id": qid,
                "question_text_canonical": CONCEPT_BY_ID[qid].canonical if qid in CONCEPT_BY_ID else "",
                "first_attempt_ts": r.get("ts_iso", ""),
                "last_attempt_ts": r.get("ts_iso", ""),
                "duration_seconds": 0,
                "total_attempts": 0,
                "completion_binary": 0,
                "completion_ts": "",
                "attempts_to_completion": "",
                "successful_interactions": 0,
                "completion_rate": 0.0,
                "latency_sum_ms": 0,
                "latency_avg_ms": 0,
                "latency_max_ms": 0,
                "TiASR_sum_ms": 0, "TiASR_avg_ms": 0,
                "Tiprompt_sum_ms": 0, "Tiprompt_avg_ms": 0,
                "TiLLM_sum_ms": 0, "TiLLM_avg_ms": 0,
                "Tiguardrail_sum_ms": 0, "Tiguardrail_avg_ms": 0,
                "Tiplanning_sum_ms": 0, "Tiplanning_avg_ms": 0,
                "intent_debugging_count": 0,
                "intent_conceptual_count": 0,
                "intent_procedural_count": 0,
                "P_D": 0.0, "P_C": 0.0, "P_P": 0.0,
                "compliance_sum": 0,
                "compliance_total": 0,
                "compliance_rate": 0.0,
                "snippet_included_count": 0,
                "shared_difficulty_triggered": 0,
                "shared_event_id": "",
                "shared_window_student_count_at_trigger": "",
                "shared_events_total_M": total_events,
            }

        a = agg[key]
        a["total_attempts"] += 1

        ts = r.get("ts_iso", "")
        if ts and ts < a["first_attempt_ts"]:
            a["first_attempt_ts"] = ts
        if ts and ts > a["last_attempt_ts"]:
            a["last_attempt_ts"] = ts

        completed = str(r.get("completed") or "0") in ("1", "True", "true")
        attempt_num = int(r.get("attempt_number") or 0)
        if completed:
            a["completion_binary"] = 1
            if not a["completion_ts"]:
                a["completion_ts"] = ts
                a["attempts_to_completion"] = str(attempt_num)

        try:
            L = int(r.get("latency_ms") or 0)
        except Exception:
            L = 0
        a["latency_sum_ms"] += L
        a["latency_max_ms"] = max(a["latency_max_ms"], L)
        a["TiLLM_sum_ms"] += L

        intent = _intent_category(r.get("student_question_text", ""))
        if intent == "D":
            a["intent_debugging_count"] += 1
        elif intent == "C":
            a["intent_conceptual_count"] += 1
        else:
            a["intent_procedural_count"] += 1

        Ci = _hint_first_compliance(r)
        a["compliance_sum"] += Ci
        a["compliance_total"] += 1

        if str(r.get("included_code_fragment") or "0") == "1":
            a["snippet_included_count"] += 1

        a["successful_interactions"] = 1

        if idx in event_id_by_idx:
            a["shared_difficulty_triggered"] = 1
            a["shared_event_id"] = str(event_id_by_idx[idx])

    out = []
    for _, a in agg.items():
        n = max(1, a["total_attempts"])
        a["duration_seconds"] = max(0, int(_parse_ts_iso(a["last_attempt_ts"]) - _parse_ts_iso(a["first_attempt_ts"])))
        a["latency_avg_ms"] = round(a["latency_sum_ms"] / n, 2)
        a["TiASR_avg_ms"] = round(a["TiASR_sum_ms"] / n, 2)
        a["Tiprompt_avg_ms"] = round(a["Tiprompt_sum_ms"] / n, 2)
        a["TiLLM_avg_ms"] = round(a["TiLLM_sum_ms"] / n, 2)
        a["Tiguardrail_avg_ms"] = round(a["Tiguardrail_sum_ms"] / n, 2)
        a["Tiplanning_avg_ms"] = round(a["Tiplanning_sum_ms"] / n, 2)
        a["P_D"] = round(a["intent_debugging_count"] / n, 4)
        a["P_C"] = round(a["intent_conceptual_count"] / n, 4)
        a["P_P"] = round(a["intent_procedural_count"] / n, 4)
        a["compliance_rate"] = round(a["compliance_sum"] / max(1, a["compliance_total"]), 4)
        a["completion_rate"] = 1.0 if a["completion_binary"] else 0.0
        out.append(a)
    return out

def write_evaluation_csv(path: Path = EVAL_AGG_PATH) -> None:
    rows = build_evaluation_rows()
    fields = [
        "student_id", "question_id", "question_text_canonical",
        "first_attempt_ts", "last_attempt_ts", "duration_seconds",
        "total_attempts", "completion_binary", "completion_ts", "attempts_to_completion",
        "successful_interactions", "completion_rate",
        "latency_sum_ms", "latency_avg_ms", "latency_max_ms",
        "TiASR_sum_ms", "TiASR_avg_ms", "Tiprompt_sum_ms", "Tiprompt_avg_ms", "TiLLM_sum_ms", "TiLLM_avg_ms",
        "Tiguardrail_sum_ms", "Tiguardrail_avg_ms", "Tiplanning_sum_ms", "Tiplanning_avg_ms",
        "intent_debugging_count", "intent_conceptual_count", "intent_procedural_count", "P_D", "P_C", "P_P",
        "compliance_sum", "compliance_total", "compliance_rate",
        "snippet_included_count",
        "shared_difficulty_triggered", "shared_event_id", "shared_window_student_count_at_trigger",
        "shared_events_total_M",
    ]
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
