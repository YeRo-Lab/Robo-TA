#!/usr/bin/env python3
# qi_camera_bridge.py  (Python 3.5 only)

from __future__ import print_function

import struct
import os
import sys
import time

import qi

# ------------------------------------------------------------
# Default robot connection
# ------------------------------------------------------------
ROBOT_IP = os.environ.get("PEPPER_IP", "10.201.168.249")
ROBOT_PORT = int(os.environ.get("PEPPER_PORT", "9559"))

# ------------------------------------------------------------
# ALVideoDevice constants
# Based on Aldebaran / SoftBank docs and examples:
#   resolution 1 = QVGA = 320x240
#   colorSpace 11 = RGB
#   camera 0 = top camera
#   camera 1 = bottom camera
# ------------------------------------------------------------
DEFAULT_CAMERA = 0
DEFAULT_RESOLUTION = 1   # QVGA
DEFAULT_COLORSPACE = 11  # RGB
DEFAULT_FPS = 10

# Binary header:
# 4 bytes magic
# 4 bytes width
# 4 bytes height
# 4 bytes channels
# 4 bytes payload length
HEADER_STRUCT = struct.Struct(">4sIIII")
MAGIC = b"QCAM"


def eprint(*args):
    print(*args, file=sys.stderr)


def parse_args(argv):
    camera = DEFAULT_CAMERA
    resolution = DEFAULT_RESOLUTION
    colorspace = DEFAULT_COLORSPACE
    fps = DEFAULT_FPS

    i = 0
    while i < len(argv):
        token = argv[i]
        if token == "--camera" and i + 1 < len(argv):
            camera = int(argv[i + 1])
            i += 2
        elif token == "--resolution" and i + 1 < len(argv):
            resolution = int(argv[i + 1])
            i += 2
        elif token == "--colorspace" and i + 1 < len(argv):
            colorspace = int(argv[i + 1])
            i += 2
        elif token == "--fps" and i + 1 < len(argv):
            fps = int(argv[i + 1])
            i += 2
        else:
            i += 1

    return camera, resolution, colorspace, fps


def write_frame(width, height, channels, payload):
    header = HEADER_STRUCT.pack(MAGIC, width, height, channels, len(payload))
    sys.stdout.buffer.write(header)
    sys.stdout.buffer.write(payload)
    sys.stdout.buffer.flush()


def main():
    camera, resolution, colorspace, fps = parse_args(sys.argv[1:])
    eprint("qi_camera_bridge starting...")

    video_client = None

    try:
        session = qi.Session()
        session.connect("tcp://" + ROBOT_IP + ":" + str(ROBOT_PORT))

        video = session.service("ALVideoDevice")

        # Unique subscriber name
        subscriber_name = "python_qi_camera_bridge_" + str(int(time.time()))

        # subscribeCamera(name, cameraIndex, resolution, colorSpace, fps)
        video_client = video.subscribeCamera(
            subscriber_name,
            camera,
            resolution,
            colorspace,
            fps
        )

        eprint("qi_camera_bridge connected.")
        eprint("camera={}, resolution={}, colorspace={}, fps={}".format(
            camera, resolution, colorspace, fps
        ))

        while True:
            frame = video.getImageRemote(video_client)

            if frame is None:
                time.sleep(0.02)
                continue

            # Standard ALVideoDevice frame layout:
            # [0]=width, [1]=height, [2]=layers/channels, ... [6]=image bytes
            width = int(frame[0])
            height = int(frame[1])
            channels = int(frame[2])
            data = frame[6]

            if data is None:
                time.sleep(0.02)
                continue

            if isinstance(data, str):
                # Python 3.5 qi sometimes returns bytes-like as str in old bindings
                payload = data.encode("latin1")
            else:
                payload = bytes(data)

            expected = width * height * channels
            if len(payload) != expected:
                # Skip malformed frame rather than crashing
                continue

            write_frame(width, height, channels, payload)

    except KeyboardInterrupt:
        pass
    except Exception as exc:
        eprint("Camera bridge error:", exc)
        sys.exit(2)
    finally:
        try:
            if video_client is not None:
                video.unsubscribe(video_client)
        except Exception:
            pass


if __name__ == "__main__":
    main()