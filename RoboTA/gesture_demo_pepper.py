#!/usr/bin/env python3
"""
gesture_demo_laptop3.py

Standalone Pepper-camera raised-hand target detector for Robo-TA.

Purpose:
- Read Pepper camera frames through a Python 3.5 Qi bridge
- Run MediaPipe pose-based raised-hand detection in Python 3.13
- Lock onto one persistent raised-hand target
- Print target center for future navigation integration
- Speak once through Pepper when a target becomes locked

This file is standalone and does not import TALab9.py.
"""

from __future__ import annotations

import math
import struct
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

# -------------------------------------------------------------------
# EDIT THESE PATHS FOR YOUR MACHINE
# -------------------------------------------------------------------
PYTHON35_PATH = r"C:\Users\Zach Carter\PycharmProjects\QiWorkingVenv\.pyenv\pyenv-win\versions\3.5.4\python.exe"
QI_TTS_BRIDGE_PATH = r"C:\Users\Zach Carter\PycharmProjects\QiDevDir\qi_tts_bridge2.py"
QI_CAMERA_BRIDGE_PATH = r"C:\Users\Zach Carter\PycharmProjects\QiDevDir\qi_camera_bridge.py"

# -------------------------------------------------------------------
# MODEL / PEPPER CAMERA SETTINGS
# -------------------------------------------------------------------
PROJECT_DIR = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_DIR / "pose_landmarker_lite.task"

# Pepper camera choice:
# 0 = top camera
# 1 = bottom camera
PEPPER_CAMERA_INDEX = 0

# ALVideoDevice values:
# resolution 1 = QVGA = 320x240
# colorspace 11 = RGB
PEPPER_RESOLUTION = 1
PEPPER_COLORSPACE = 11
PEPPER_FPS = 10

# Whether to mirror the image for display only
MIRROR_DISPLAY = False

# -------------------------------------------------------------------
# MEDIAPIPE SETTINGS
# -------------------------------------------------------------------
NUM_POSES = 4
MIN_POSE_DETECTION_CONFIDENCE = 0.55
MIN_POSE_PRESENCE_CONFIDENCE = 0.55
MIN_TRACKING_CONFIDENCE = 0.55

# -------------------------------------------------------------------
# LANDMARK QUALITY FILTERS
# -------------------------------------------------------------------
MIN_VISIBILITY = 0.50
MIN_PRESENCE = 0.50

# -------------------------------------------------------------------
# GESTURE GEOMETRY FILTERS
# -------------------------------------------------------------------
MIN_ARM_SEGMENT_PIXELS = 18.0
MAX_ARM_LENGTH_RATIO = 5.4
MIN_VERTICAL_RAISE_PIXELS = 10.0
MAX_EDGE_MARGIN_PIXELS = 8

# -------------------------------------------------------------------
# TARGET STATE MACHINE SETTINGS
# -------------------------------------------------------------------
LOCK_REQUIRED_FRAMES = 5
LOST_REQUIRED_FRAMES = 48
TARGET_MATCH_RADIUS_PIXELS = 120.0
SPEECH_COOLDOWN_SECONDS = 8.0

WINDOW_NAME = "Gesture Demo - Pepper Camera"

# -------------------------------------------------------------------
# BRIDGE FRAME FORMAT
# -------------------------------------------------------------------
HEADER_STRUCT = struct.Struct(">4sIIII")
MAGIC = b"QCAM"

# -------------------------------------------------------------------
# MEDIAPIPE POSE LANDMARK INDEXES
# -------------------------------------------------------------------
LEFT_SHOULDER = 11
RIGHT_SHOULDER = 12
LEFT_ELBOW = 13
RIGHT_ELBOW = 14
LEFT_WRIST = 15
RIGHT_WRIST = 16


@dataclass
class Candidate:
    side: str
    score: float
    center_x: float
    center_y: float
    shoulder_xy: Tuple[float, float]
    elbow_xy: Tuple[float, float]
    wrist_xy: Tuple[float, float]
    pose_index: int


@dataclass
class LockedTarget:
    side: str
    center_x: float
    center_y: float
    score: float
    pose_index: int
    stable_frames: int = 0
    lost_frames: int = 0


class PepperCameraReader:
    """Reads raw RGB frames from the Python 3.5 qi_camera_bridge.py process."""

    def __init__(
        self,
        python35_path: str,
        camera_bridge_path: str,
        camera: int,
        resolution: int,
        colorspace: int,
        fps: int,
    ):
        self.python35_path = python35_path
        self.camera_bridge_path = camera_bridge_path
        self.camera = camera
        self.resolution = resolution
        self.colorspace = colorspace
        self.fps = fps
        self.proc: Optional[subprocess.Popen] = None

    def start(self) -> None:
        cmd = [
            self.python35_path,
            self.camera_bridge_path,
            "--camera", str(self.camera),
            "--resolution", str(self.resolution),
            "--colorspace", str(self.colorspace),
            "--fps", str(self.fps),
        ]

        self.proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            bufsize=0,
        )

    def _read_exact(self, n: int) -> bytes:
        if self.proc is None or self.proc.stdout is None:
            raise RuntimeError("Camera bridge not started.")

        chunks = []
        remaining = n
        while remaining > 0:
            chunk = self.proc.stdout.read(remaining)
            if not chunk:
                self._dump_stderr()
                raise RuntimeError("Camera bridge closed unexpectedly.")
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    def _dump_stderr(self) -> None:
        """Try to print any bridge stderr output for debugging."""
        if self.proc is None or self.proc.stderr is None:
            return
        try:
            err = self.proc.stderr.read1(4096) if hasattr(self.proc.stderr, "read1") else self.proc.stderr.read(4096)
            if err:
                try:
                    print("Camera bridge stderr:\n" + err.decode("utf-8", errors="replace"))
                except Exception:
                    print("Camera bridge stderr (raw):", err)
        except Exception:
            pass

    def _find_magic(self) -> None:
        """
        Scan stdout until the QCAM magic bytes are found.
        This makes startup more robust if the bridge or qi prints stray bytes first.
        """
        if self.proc is None or self.proc.stdout is None:
            raise RuntimeError("Camera bridge not started.")

        window = b""
        max_scan = 65536  # safety cap so we do not scan forever
        scanned = 0

        while scanned < max_scan:
            chunk = self.proc.stdout.read(1)
            if not chunk:
                self._dump_stderr()
                raise RuntimeError("Camera bridge closed before sending frame data.")

            window += chunk
            scanned += 1

            if len(window) > 4:
                window = window[-4:]

            if window == MAGIC:
                return

        self._dump_stderr()
        raise RuntimeError("Could not find QCAM frame header in camera bridge output.")

    def read(self) -> np.ndarray:
        # First synchronize to the stream
        self._find_magic()

        # We already consumed the 4-byte magic, so read the remaining header fields:
        # width, height, channels, payload_len = 4 ints = 16 bytes
        rest = self._read_exact(16)
        width, height, channels, payload_len = struct.unpack(">IIII", rest)

        if width <= 0 or height <= 0 or channels <= 0 or payload_len <= 0:
            self._dump_stderr()
            raise RuntimeError(
                "Invalid frame metadata from bridge: "
                f"width={width}, height={height}, channels={channels}, payload_len={payload_len}"
            )

        payload = self._read_exact(payload_len)

        expected = width * height * channels
        if payload_len != expected:
            raise RuntimeError(
                f"Unexpected payload size: got {payload_len}, expected {expected}"
            )

        frame = np.frombuffer(payload, dtype=np.uint8).reshape((height, width, channels))
        return frame

    def stop(self) -> None:
        if self.proc is not None:
            try:
                self.proc.terminate()
            except Exception:
                pass
            self.proc = None

def pepper_say(text: str, mode: str = "individual") -> None:
    try:
        subprocess.Popen([PYTHON35_PATH, QI_TTS_BRIDGE_PATH, "--mode", mode, text])
    except Exception as exc:
        print("Pepper speech error:", exc)


def require_files() -> None:
    if not MODEL_PATH.exists():
        print(f"ERROR: Missing model file:\n  {MODEL_PATH}")
        print("Download the Pose Landmarker lite model and save it in this folder as:")
        print(f"  {MODEL_PATH.name}")
        sys.exit(1)

    for label, p in [
        ("PYTHON35_PATH", PYTHON35_PATH),
        ("QI_TTS_BRIDGE_PATH", QI_TTS_BRIDGE_PATH),
        ("QI_CAMERA_BRIDGE_PATH", QI_CAMERA_BRIDGE_PATH),
    ]:
        if not Path(p).exists():
            print(f"ERROR: {label} does not exist:\n  {p}")
            sys.exit(1)


def get_landmark_xy(landmark, width: int, height: int) -> Tuple[float, float]:
    return float(landmark.x * width), float(landmark.y * height)


def landmark_quality_ok(landmark) -> bool:
    visibility = getattr(landmark, "visibility", 1.0)
    presence = getattr(landmark, "presence", 1.0)
    return visibility >= MIN_VISIBILITY and presence >= MIN_PRESENCE


def point_inside_safe_region(x: float, y: float, width: int, height: int) -> bool:
    return (
        MAX_EDGE_MARGIN_PIXELS <= x <= (width - MAX_EDGE_MARGIN_PIXELS)
        and MAX_EDGE_MARGIN_PIXELS <= y <= (height - MAX_EDGE_MARGIN_PIXELS)
    )


def distance(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def select_arm_landmarks(pose_landmarks, side: str):
    if side == "left":
        return (
            pose_landmarks[LEFT_SHOULDER],
            pose_landmarks[LEFT_ELBOW],
            pose_landmarks[LEFT_WRIST],
        )
    return (
        pose_landmarks[RIGHT_SHOULDER],
        pose_landmarks[RIGHT_ELBOW],
        pose_landmarks[RIGHT_WRIST],
    )


def build_candidate(
    pose_landmarks,
    pose_index: int,
    side: str,
    width: int,
    height: int,
) -> Optional[Candidate]:
    shoulder_lm, elbow_lm, wrist_lm = select_arm_landmarks(pose_landmarks, side)

    if not (
        landmark_quality_ok(shoulder_lm)
        and landmark_quality_ok(elbow_lm)
        and landmark_quality_ok(wrist_lm)
    ):
        return None

    shoulder_xy = get_landmark_xy(shoulder_lm, width, height)
    elbow_xy = get_landmark_xy(elbow_lm, width, height)
    wrist_xy = get_landmark_xy(wrist_lm, width, height)

    if not (
        point_inside_safe_region(*shoulder_xy, width, height)
        and point_inside_safe_region(*elbow_xy, width, height)
        and point_inside_safe_region(*wrist_xy, width, height)
    ):
        return None

    upper_len = distance(shoulder_xy, elbow_xy)
    lower_len = distance(elbow_xy, wrist_xy)

    if upper_len < MIN_ARM_SEGMENT_PIXELS or lower_len < MIN_ARM_SEGMENT_PIXELS:
        return None

    if lower_len > (upper_len * MAX_ARM_LENGTH_RATIO):
        return None

    sx, sy = shoulder_xy
    ex, ey = elbow_xy
    wx, wy = wrist_xy

    wrist_above_elbow = wy < (ey - MIN_VERTICAL_RAISE_PIXELS)
    elbow_above_shoulder = ey < (sy - MIN_VERTICAL_RAISE_PIXELS)

    if not (wrist_above_elbow and elbow_above_shoulder):
        return None

    center_x = (ex + wx) / 2.0
    center_y = (ey + wy) / 2.0

    visibility_score = (
        getattr(shoulder_lm, "visibility", 1.0)
        + getattr(elbow_lm, "visibility", 1.0)
        + getattr(wrist_lm, "visibility", 1.0)
    ) / 3.0

    raise_strength = ((ey - wy) + (sy - ey)) / 2.0
    normalized_raise = min(1.0, max(0.0, raise_strength / 120.0))

    score = (0.65 * visibility_score) + (0.35 * normalized_raise)

    return Candidate(
        side=side,
        score=score,
        center_x=center_x,
        center_y=center_y,
        shoulder_xy=shoulder_xy,
        elbow_xy=elbow_xy,
        wrist_xy=wrist_xy,
        pose_index=pose_index,
    )


def find_candidates(result, width: int, height: int) -> List[Candidate]:
    candidates: List[Candidate] = []

    if not result.pose_landmarks:
        return candidates

    for pose_index, pose_landmarks in enumerate(result.pose_landmarks):
        left_candidate = build_candidate(pose_landmarks, pose_index, "left", width, height)
        right_candidate = build_candidate(pose_landmarks, pose_index, "right", width, height)

        if left_candidate is not None:
            candidates.append(left_candidate)
        if right_candidate is not None:
            candidates.append(right_candidate)

    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates


def find_best_match(
    locked: LockedTarget,
    candidates: List[Candidate],
) -> Optional[Candidate]:
    best: Optional[Candidate] = None
    best_dist = float("inf")

    for cand in candidates:
        d = math.hypot(cand.center_x - locked.center_x, cand.center_y - locked.center_y)
        if d <= TARGET_MATCH_RADIUS_PIXELS and d < best_dist:
            best = cand
            best_dist = d

    return best


def draw_candidate(frame, candidate: Candidate, color: Tuple[int, int, int], label: str) -> None:
    sx, sy = map(int, candidate.shoulder_xy)
    ex, ey = map(int, candidate.elbow_xy)
    wx, wy = map(int, candidate.wrist_xy)
    cx, cy = int(candidate.center_x), int(candidate.center_y)

    cv2.line(frame, (sx, sy), (ex, ey), color, 3)
    cv2.line(frame, (ex, ey), (wx, wy), color, 3)

    cv2.circle(frame, (sx, sy), 5, color, -1)
    cv2.circle(frame, (ex, ey), 5, color, -1)
    cv2.circle(frame, (wx, wy), 6, color, -1)

    cv2.circle(frame, (cx, cy), 8, color, 2)
    cv2.putText(
        frame,
        label,
        (cx + 10, cy - 10),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        color,
        2,
    )


def put_status_text(frame, lines: List[str], color: Tuple[int, int, int]) -> None:
    y = 30
    for line in lines:
        cv2.putText(
            frame,
            line,
            (20, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2,
        )
        y += 28


def main() -> None:
    require_files()

    camera_reader = PepperCameraReader(
        python35_path=PYTHON35_PATH,
        camera_bridge_path=QI_CAMERA_BRIDGE_PATH,
        camera=PEPPER_CAMERA_INDEX,
        resolution=PEPPER_RESOLUTION,
        colorspace=PEPPER_COLORSPACE,
        fps=PEPPER_FPS,
    )
    camera_reader.start()

    BaseOptions = mp_python.BaseOptions
    PoseLandmarkerOptions = vision.PoseLandmarkerOptions
    RunningMode = vision.RunningMode

    options = PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
        running_mode=RunningMode.VIDEO,
        num_poses=NUM_POSES,
        min_pose_detection_confidence=MIN_POSE_DETECTION_CONFIDENCE,
        min_pose_presence_confidence=MIN_POSE_PRESENCE_CONFIDENCE,
        min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
        output_segmentation_masks=False,
    )

    print("Starting persistent raised-hand target detector (Pepper camera)...")
    print("Press Q or ESC to quit.")

    state = "SEARCHING"
    candidate_frames = 0
    locked_target: Optional[LockedTarget] = None
    last_speech_time = 0.0
    timestamp_ms = 0

    try:
        with vision.PoseLandmarker.create_from_options(options) as landmarker:
            while True:
                frame = camera_reader.read()

                if MIRROR_DISPLAY:
                    frame = cv2.flip(frame, 1)

                rgb = frame.copy()
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

                timestamp_ms += 1000 // max(1, PEPPER_FPS)
                result = landmarker.detect_for_video(mp_image, timestamp_ms)

                height, width = frame.shape[:2]
                candidates = find_candidates(result, width, height)

                best_candidate = candidates[0] if candidates else None
                matched_candidate = None

                if locked_target is None:
                    if best_candidate is None:
                        state = "SEARCHING"
                        candidate_frames = 0
                    else:
                        candidate_frames += 1
                        state = "CANDIDATE_SEEN"

                        if candidate_frames >= LOCK_REQUIRED_FRAMES:
                            locked_target = LockedTarget(
                                side=best_candidate.side,
                                center_x=best_candidate.center_x,
                                center_y=best_candidate.center_y,
                                score=best_candidate.score,
                                pose_index=best_candidate.pose_index,
                                stable_frames=candidate_frames,
                                lost_frames=0,
                            )
                            state = "LOCKED"

                            now = time.time()
                            if (now - last_speech_time) >= SPEECH_COOLDOWN_SECONDS:
                                pepper_say("I see a raised hand. I will be with you shortly.")
                                last_speech_time = now

                            print(
                                f"LOCKED target: side={locked_target.side}, "
                                f"x={int(locked_target.center_x)}, y={int(locked_target.center_y)}, "
                                f"score={locked_target.score:.2f}"
                            )
                            candidate_frames = 0
                else:
                    matched_candidate = find_best_match(locked_target, candidates)

                    if matched_candidate is not None:
                        locked_target.center_x = matched_candidate.center_x
                        locked_target.center_y = matched_candidate.center_y
                        locked_target.score = matched_candidate.score
                        locked_target.pose_index = matched_candidate.pose_index
                        locked_target.side = matched_candidate.side
                        locked_target.stable_frames += 1
                        locked_target.lost_frames = 0
                        state = "LOCKED"
                    else:
                        locked_target.lost_frames += 1
                        state = "LOST"

                        if locked_target.lost_frames >= LOST_REQUIRED_FRAMES:
                            print("Target released: lost for too many frames.")
                            locked_target = None
                            candidate_frames = 0
                            state = "SEARCHING"

                display_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

                for idx, cand in enumerate(candidates[:6]):
                    label = f"C{idx+1} {cand.side} {cand.score:.2f}"
                    draw_candidate(display_frame, cand, (120, 120, 120), label)

                if locked_target is not None:
                    if matched_candidate is not None:
                        draw_candidate(display_frame, matched_candidate, (0, 255, 0), "LOCKED")
                    else:
                        cx, cy = int(locked_target.center_x), int(locked_target.center_y)
                        cv2.circle(display_frame, (cx, cy), 14, (0, 165, 255), 3)
                        cv2.putText(
                            display_frame,
                            "LOST",
                            (cx + 10, cy - 10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (0, 165, 255),
                            2,
                        )
                elif best_candidate is not None:
                    draw_candidate(display_frame, best_candidate, (255, 200, 0), "BEST")

                if locked_target is None:
                    lines = [
                        f"State: {state}",
                        f"Candidates: {len(candidates)}",
                        f"Candidate frames: {candidate_frames}/{LOCK_REQUIRED_FRAMES}",
                        f"Pepper camera: {PEPPER_CAMERA_INDEX}",
                    ]
                    color = (255, 200, 0) if best_candidate is not None else (0, 0, 255)
                else:
                    lines = [
                        f"State: {state}",
                        f"Locked side: {locked_target.side}",
                        f"Target center: ({int(locked_target.center_x)}, {int(locked_target.center_y)})",
                        f"Score: {locked_target.score:.2f}",
                        f"Lost frames: {locked_target.lost_frames}/{LOST_REQUIRED_FRAMES}",
                        f"Pepper camera: {PEPPER_CAMERA_INDEX}",
                    ]
                    color = (0, 255, 0) if state == "LOCKED" else (0, 165, 255)

                put_status_text(display_frame, lines, color)

                cv2.imshow(WINDOW_NAME, display_frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q") or key == 27:
                    break

    finally:
        camera_reader.stop()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()