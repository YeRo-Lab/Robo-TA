Robo-TA Lab 9 System
====================

Run:
    python run_lab9.py

Before using Pepper hardware features, SSH into Pepper/YeRo, navigate to the folder that contains backend_naoqi.sh, and run:
    ./backend_naoqi.sh run

Main files:
- run_lab9.py                    Entry point
- Nav-SysController.py           Navigation and raised-hand patrol controller
- Nav-MovementBridge.py          Pepper movement bridge
- qi_camera_bridge.py            Pepper camera bridge
- qi_tts_bridge2.py              Pepper text-to-speech bridge
- qi_led_bridge2.py              Pepper LED bridge
- robo_ta_lab9/app.py            Flask routes and app boot
- robo_ta_lab9/ta_engine.py      Shared TA reasoning core
- robo_ta_lab9/broadcast.py      Shared-difficulty and broadcast logic
- robo_ta_lab9/nav_client.py     Navigation subprocess client
- robo_ta_lab9/robot_io.py       YeRo TTS and LED bridge calls
- robo_ta_lab9/state_store.py    Robot, broadcast, and student state
- robo_ta_lab9/metrics.py        Metrics and evaluation CSV
- robo_ta_lab9/concepts_lab9.py  Lab 9 concepts
- robo_ta_lab9/integration_points.py  Compatibility wrappers for future gesture/speech integration

Environment:
- Set OPENAI_API_KEY before running the app.
- Confirm PYTHON35_PATH in robo_ta_lab9/config.py points to the Python 3.5 Qi environment.
- Confirm Pepper/YeRo is reachable at the configured IP address.

Active state machine:
- PATROL
- STUDENT_SPEECH
- ANNOUNCING

PATROL handles both student navigation and board/projector navigation.
