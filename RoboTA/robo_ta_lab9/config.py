from pathlib import Path
import os

# Status endpoint while the Flask app is running:
# http://localhost:5005/robot/status

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

# Python 3.5 is required for the Pepper/NAOqi Qi bridge scripts.
# Override these values with environment variables when moving the project to a new machine.
PYTHON35_PATH = os.environ.get(
    "PYTHON35_PATH",
    r"C:\Users\Zach Carter\PycharmProjects\QiWorkingVenv\.pyenv\pyenv-win\versions\3.5.4\python.exe",
)

QI_BRIDGE_PATH = os.environ.get("QI_BRIDGE_PATH", str(PROJECT_ROOT / "qi_tts_bridge2.py"))
QI_LED_BRIDGE_PATH = os.environ.get("QI_LED_BRIDGE_PATH", str(PROJECT_ROOT / "qi_led_bridge2.py"))

NAV_SYS_PATH = os.environ.get("NAV_SYS_PATH", str(PROJECT_ROOT / "Nav-SysController.py"))
MOVEMENT_BRIDGE_PATH = os.environ.get("MOVEMENT_BRIDGE_PATH", str(PROJECT_ROOT / "Nav-MovementBridge.py"))

HOST = os.environ.get("ROBO_TA_HOST", "0.0.0.0")
PORT = int(os.environ.get("ROBO_TA_PORT", "5005"))
DEBUG = os.environ.get("ROBO_TA_DEBUG", "1").strip().lower() in ("1", "true", "yes", "on")

MODEL_CHAT = os.environ.get("ROBO_TA_MODEL_CHAT", "gpt-4o-mini")
MODEL_EMBED = os.environ.get("ROBO_TA_MODEL_EMBED", "text-embedding-3-small")

SIM_THRESHOLD = float(os.environ.get("ROBO_TA_SIM_THRESHOLD", "0.72"))
SIM_GAP_THRESHOLD = float(os.environ.get("ROBO_TA_SIM_GAP_THRESHOLD", "0.03"))

MAX_HINT_CHARS = int(os.environ.get("ROBO_TA_MAX_HINT_CHARS", "600"))
ATTEMPT_CODE_SNIPPET_AT = int(os.environ.get("ROBO_TA_ATTEMPT_CODE_SNIPPET_AT", "3"))
COMPLETION_JUDGE_AFTER_ATTEMPT = int(os.environ.get("ROBO_TA_COMPLETION_JUDGE_AFTER_ATTEMPT", "2"))

METRICS_PATH = Path(os.environ.get("ROBO_TA_METRICS_PATH", str(PROJECT_ROOT / "metrics.csv")))
EVAL_AGG_PATH = Path(os.environ.get("ROBO_TA_EVAL_AGG_PATH", str(PROJECT_ROOT / "evaluation_aggregated.csv")))

STUDENTS = ["Student 1", "Student 2", "Student 3"]

# OpenAI credentials must come from the environment. Do not commit API keys.
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
API_KEY = OPENAI_API_KEY  # Compatibility alias for older imports.

SHARED_WINDOW_SECONDS = int(os.environ.get("ROBO_TA_SHARED_WINDOW_SECONDS", str(5 * 60)))
SHARED_STUDENT_THRESHOLD = int(os.environ.get("ROBO_TA_SHARED_STUDENT_THRESHOLD", "3"))
AUTO_BROADCAST_COOLDOWN_SECONDS = int(os.environ.get("ROBO_TA_AUTO_BROADCAST_COOLDOWN_SECONDS", str(3 * 60)))

PEPPER_AUDIO_URL = os.environ.get("PEPPER_AUDIO_URL", "http://10.201.168.249:8000/audio")
PEPPER_TRANSCRIBE_MODEL = os.environ.get("PEPPER_TRANSCRIBE_MODEL", "gpt-4o-mini-transcribe")
