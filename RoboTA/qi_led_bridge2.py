#!/usr/bin/env python3
# qi_led_bridge2.py  (Python 3.5 only)

import os
import sys
import time
import qi

ROBOT_IP = os.environ.get("PEPPER_IP", "10.201.168.249")
ROBOT_PORT = int(os.environ.get("PEPPER_PORT", "9559"))

COLOR_MAP = {
    "blue": 0x0000FF,
    "green": 0x00FF00,
    "white": 0xFFFFFF,
    "off": 0x000000,
}


def main():
    if len(sys.argv) < 2:
        print("No LED color provided.")
        sys.exit(1)

    color_name = (sys.argv[1] or "").strip().lower()
    rgb = COLOR_MAP.get(color_name)
    if rgb is None:
        print("Unsupported LED color:", color_name)
        sys.exit(1)

    try:
        session = qi.Session()
        session.connect("tcp://" + ROBOT_IP + ":" + str(ROBOT_PORT))
        leds = session.service("ALLeds")
        leds.fadeRGB("FaceLeds", rgb, 0.15)
        time.sleep(0.2)
    except Exception as e:
        print("LED bridge error:", e)
        sys.exit(2)


if __name__ == "__main__":
    main()
