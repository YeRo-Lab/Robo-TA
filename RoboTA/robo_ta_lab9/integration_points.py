"""
Clearly identified placeholders for future Pepper camera/microphone integration.

These are intentionally stubs for the next phase:
- Pepper camera / gesture recognition
- Pepper microphone / speech capture
- hand raise detection loop
- speech turn capture loop
"""

from typing import Optional

from .pepper_http_mic import get_pepper_http_transcript

def gesture_loop_placeholder() -> None:
    """
    FUTURE WORK:
    Replace this with the real YeRo gesture-recognition loop.

    Intended behavior:
    - Read Pepper camera frames
    - Detect a raised hand
    - Trigger navigation to the student
    - Eventually call into the TA speech submission flow
    """
    print("[PLACEHOLDER] gesture_loop_placeholder() not implemented yet.")

def pepper_mic_capture_placeholder() -> Optional[str]:
    """
    Capture one spoken turn from Pepper's HTTP audio backend and return a transcript.
    This function preserves the original placeholder name so existing imports stay valid.
    """
    return get_pepper_http_transcript()

def full_robot_interaction_placeholder() -> None:
    """
    FUTURE WORK:
    This is the natural future home for:
    - gesture detection
    - nav to student
    - Pepper mic listening
    - transcript -> /speech_submit or direct TA core
    """
    print("[PLACEHOLDER] full_robot_interaction_placeholder() not implemented yet.")
