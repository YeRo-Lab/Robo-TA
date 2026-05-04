import subprocess
from .config import PYTHON35_PATH, QI_BRIDGE_PATH, QI_LED_BRIDGE_PATH
from .utils import sanitize_ascii


def _run_bridge(cmd: list[str], wait: bool = False) -> None:
    if wait:
        subprocess.run(cmd, check=False)
    else:
        subprocess.Popen(cmd)


def yero_say(text: str, mode: str = "individual", wait: bool = False) -> None:
    text = sanitize_ascii(text)
    if not text:
        return
    try:
        cmd = [PYTHON35_PATH, QI_BRIDGE_PATH, "--mode", mode, text]
        _run_bridge(cmd, wait=wait)
        print(f"[Robo-TA] Sent to YeRo ({mode}): {text}")
    except Exception as e:
        print("[Robo-TA] ERROR launching qi_tts_bridge:", e)
        print("[Robo-TA] Fallback - would have spoken:", text)


def set_eye_leds(color: str, wait: bool = False) -> None:
    color = sanitize_ascii((color or '').strip().lower())
    if not color:
        return
    try:
        cmd = [PYTHON35_PATH, QI_LED_BRIDGE_PATH, color]
        _run_bridge(cmd, wait=wait)
        print(f"[Robo-TA] Set eye LEDs: {color}")
    except Exception as e:
        print("[Robo-TA] ERROR launching qi_led_bridge:", e)


def reset_eye_leds(wait: bool = False) -> None:
    set_eye_leds('white', wait=wait)
