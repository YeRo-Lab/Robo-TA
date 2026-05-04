#!/usr/bin/env python3
# qi_tts_bridge2.py  (Python 3.5 only)

import os
import sys
import time
import qi

# Default robot connection (change if needed)
#ROBOT_IP = "172.20.10.4"
ROBOT_IP = os.environ.get("PEPPER_IP", "10.201.168.249")
ROBOT_PORT = int(os.environ.get("PEPPER_PORT", "9559"))

def parse_args(argv):
    mode = "individual"
    text_parts = []

    i = 0
    while i < len(argv):
        if argv[i] == "--mode" and i + 1 < len(argv):
            mode = argv[i + 1].strip().lower()
            i += 2
        else:
            text_parts.append(argv[i])
            i += 1

    text = " ".join(text_parts).strip()
    return mode, text

def main():
    if len(sys.argv) < 2:
        print("No text provided to speak.")
        sys.exit(1)

    mode, text = parse_args(sys.argv[1:])
    if not text:
        print("No text provided to speak.")
        sys.exit(1)

    try:
        session = qi.Session()
        session.connect("tcp://" + ROBOT_IP + ":" + str(ROBOT_PORT))

        tts = session.service("ALTextToSpeech")
        audio = None
        try:
            audio = session.service("ALAudioDevice")
        except Exception:
            audio = None

        # Mode-based volume
        # Pepper volumes are typically 0.0 - 1.0
        if audio is not None:
            try:
                if mode == "broadcast":
                    audio.setOutputVolume(35)  # percent (Pepper often supports 0-100)
                else:
                    audio.setOutputVolume(35)
            except Exception:
                # Some setups only support float volume via other service; ignore if fails
                pass

        # Optional attention getter for broadcast mode (short).
        # ALAudioDevice may be unavailable on some Pepper/NAOqi setups, so the
        # volume bump must remain optional.
        if mode == "broadcast":
            tts.say("hmmm")
            if audio is not None:
                try:
                    audio.setOutputVolume(65)
                except Exception:
                    pass
            tts.say("Hello class, may I have your attention at the board.")
            time.sleep(0.15)

        tts.say(text)
        time.sleep(0.25)

    except Exception as e:
        print("TTS bridge error:", e)
        sys.exit(2)

if __name__ == "__main__":
    main()