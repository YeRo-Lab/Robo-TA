from collections import defaultdict, deque
from dataclasses import dataclass, field
from threading import Lock
from typing import Dict, List

from .config import STUDENTS
from .concepts_lab9 import CONCEPT_IDS

@dataclass
class PQState:
    attempts: int = 0
    completed: bool = False
    first_seen_ts: float = 0.0
    completed_ts: float = 0.0
    history: List[str] = field(default_factory=list)
    last_questions: List[str] = field(default_factory=list)
    last_codes: List[str] = field(default_factory=list)
    last_completion_conf: float = 0.0

STATE: Dict[str, Dict[str, PQState]] = {
    s: {qid: PQState() for qid in CONCEPT_IDS} for s in STUDENTS
}

robot_lock = Lock()
robot_state = {
    "mode": "PATROL",  # Active modes: PATROL, STUDENT_SPEECH, ANNOUNCING
    "busy": False,
    "current_student": None,
    "pending_broadcast": False,
    "patrol_student": True,
    "patrol_projector": False,
    "location": "board",
}

broadcast_lock = Lock()
current_broadcast = {
    "active": False,
    "question_id": "",
    "title": "",
    "message": "",
    "code_snippet": "",
    "ts": 0.0,
}

shared_events = defaultdict(deque)

def get_robot_state_snapshot() -> dict:
    with robot_lock:
        return dict(robot_state)

def set_robot_state(**kwargs) -> None:
    with robot_lock:
        robot_state.update(kwargs)

def set_default_patrol_state() -> None:
    """
    When not actively speaking or executing a committed patrol,
    the robot returns to PATROL:
    - projector patrol if a projector/broadcast is pending
    - student patrol otherwise
    """
    with robot_lock:
        pending = bool(robot_state.get("pending_broadcast", False))
        robot_state["mode"] = "PATROL"
        robot_state["busy"] = False
        robot_state["current_student"] = None
        robot_state["patrol_student"] = not pending
        robot_state["patrol_projector"] = pending

def get_current_broadcast() -> dict:
    with broadcast_lock:
        return dict(current_broadcast)

def set_current_broadcast(**kwargs) -> None:
    with broadcast_lock:
        current_broadcast.update(kwargs)

def clear_current_broadcast() -> None:
    with broadcast_lock:
        current_broadcast["active"] = False
        current_broadcast["question_id"] = ""
        current_broadcast["title"] = ""
        current_broadcast["message"] = ""
        current_broadcast["code_snippet"] = ""
        current_broadcast["ts"] = 0.0
