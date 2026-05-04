
#!/usr/bin/env python3
from __future__ import annotations
import argparse
import json
import math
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

from robo_ta_lab9.config import MOVEMENT_BRIDGE_PATH, PYTHON35_PATH

STATE_PATH = Path(__file__).with_name('nav_state.json')
PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_PATH = PROJECT_ROOT / 'pose_landmarker_lite.task'
QI_CAMERA_BRIDGE_PATH = str(PROJECT_ROOT / 'qi_camera_bridge.py')

PEPPER_CAMERA_INDEX = 0
PEPPER_RESOLUTION = 1
PEPPER_COLORSPACE = 11
PEPPER_FPS = 10

NUM_POSES = 4
MIN_POSE_DETECTION_CONFIDENCE = 0.55
MIN_POSE_PRESENCE_CONFIDENCE = 0.55
MIN_TRACKING_CONFIDENCE = 0.55
MIN_VISIBILITY = 0.50
MIN_PRESENCE = 0.50
MIN_ARM_SEGMENT_PIXELS = 18.0
MAX_ARM_LENGTH_RATIO = 5.4
MIN_VERTICAL_RAISE_PIXELS = 10.0
MAX_EDGE_MARGIN_PIXELS = 8

SCAN_SETTLE_SECONDS = 4.0
TRANSITION_SECONDS = 4.0
START_ANGLE_DEG = 0.0
PREP_LEFT_ANGLE_DEG = 60.0
SECTOR_A_END_DEG = 40.0  # change this to tune Student A boundary / scan endpoint
SECTOR_B_END_DEG = -20.0 # change this to tune Student B boundary / scan endpoint
SECTOR_C_END_DEG = -60.0 # change this to tune Student C boundary / scan endpoint
END_CENTER_ANGLE_DEG = 0.0

STUDENT_LABELS = {
    'studentA': 'Student 1',
    'studentB': 'Student 2',
    'studentC': 'Student 3',
}

MOVE_ACTIONS = {
    'studentA': 'move_studentA',
    'studentB': 'move_studentB',
    'studentC': 'move_studentC',
}

RETURN_ACTIONS = {
    'studentA': 'return_A',
    'studentB': 'return_B',
    'studentC': 'return_C',
}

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


class PepperCameraReader:
    def __init__(self, python35_path: str, camera_bridge_path: str, camera: int, resolution: int, colorspace: int, fps: int):
        self.python35_path = python35_path
        self.camera_bridge_path = camera_bridge_path
        self.camera = camera
        self.resolution = resolution
        self.colorspace = colorspace
        self.fps = fps
        self.proc: Optional[subprocess.Popen] = None

    def start(self) -> None:
        cmd = [
            self.python35_path, self.camera_bridge_path,
            '--camera', str(self.camera),
            '--resolution', str(self.resolution),
            '--colorspace', str(self.colorspace),
            '--fps', str(self.fps),
        ]
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)

    def _read_exact(self, n: int) -> bytes:
        if self.proc is None or self.proc.stdout is None:
            raise RuntimeError('Camera bridge not started.')
        chunks = []
        remaining = n
        while remaining > 0:
            chunk = self.proc.stdout.read(remaining)
            if not chunk:
                self._dump_stderr()
                raise RuntimeError('Camera bridge closed unexpectedly.')
            chunks.append(chunk)
            remaining -= len(chunk)
        return b''.join(chunks)

    def _dump_stderr(self) -> None:
        if self.proc is None or self.proc.stderr is None:
            return
        try:
            err = self.proc.stderr.read1(4096) if hasattr(self.proc.stderr, 'read1') else self.proc.stderr.read(4096)
            if err:
                print('[Nav-SysController] camera stderr:', err.decode('utf-8', errors='replace'), flush=True)
        except Exception:
            pass

    def _find_magic(self) -> None:
        if self.proc is None or self.proc.stdout is None:
            raise RuntimeError('Camera bridge not started.')
        magic = b'QCAM'
        window = b''
        scanned = 0
        while scanned < 65536:
            chunk = self.proc.stdout.read(1)
            if not chunk:
                self._dump_stderr()
                raise RuntimeError('Camera bridge closed before sending frame data.')
            window += chunk
            scanned += 1
            if len(window) > 4:
                window = window[-4:]
            if window == magic:
                return
        self._dump_stderr()
        raise RuntimeError('Could not find QCAM frame header in camera bridge output.')

    def read(self) -> np.ndarray:
        self._find_magic()
        rest = self._read_exact(16)
        width, height, channels, payload_len = __import__('struct').unpack('>IIII', rest)
        payload = self._read_exact(payload_len)
        expected = width * height * channels
        if payload_len != expected:
            raise RuntimeError('Unexpected payload size: got {}, expected {}'.format(payload_len, expected))
        return np.frombuffer(payload, dtype=np.uint8).reshape((height, width, channels))

    def stop(self) -> None:
        if self.proc is not None:
            try:
                self.proc.terminate()
            except Exception:
                pass
            self.proc = None


def write_state(**updates) -> None:
    state = read_state()
    state.update(updates)
    STATE_PATH.write_text(json.dumps(state), encoding='utf-8')


def read_state() -> dict:
    if not STATE_PATH.exists():
        return {
            'hand_found': False,
            'current_head_yaw_deg': 0.0,
            'latched_student': None,
            'location': 'board',
            'current_sector': None,
        }
    try:
        return json.loads(STATE_PATH.read_text(encoding='utf-8'))
    except Exception:
        return {
            'hand_found': False,
            'current_head_yaw_deg': 0.0,
            'latched_student': None,
            'location': 'board',
            'current_sector': None,
        }


def run_bridge_action(action: str, angle_deg: float | None = None, speed: float | None = None) -> None:
    cmd = [PYTHON35_PATH, MOVEMENT_BRIDGE_PATH, '--action', action]
    if angle_deg is not None:
        cmd.extend(['--angle-deg', str(angle_deg)])
    if speed is not None:
        cmd.extend(['--speed', str(speed)])
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.stdout.strip():
        print(proc.stdout.strip(), flush=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or 'Movement bridge action failed: {}'.format(action))


def move_head(angle_deg: float) -> None:
    run_bridge_action('turn_head', angle_deg=angle_deg, speed=0.2)
    write_state(current_head_yaw_deg=angle_deg)


def return_to_board_if_needed(location: str) -> str:
    if location in RETURN_ACTIONS:
        run_bridge_action(RETURN_ACTIONS[location])
        write_state(location='board', current_head_yaw_deg=0.0, current_sector=None)
        return 'board'
    return location


def get_landmark_xy(landmark, width: int, height: int) -> Tuple[float, float]:
    return float(landmark.x * width), float(landmark.y * height)


def landmark_quality_ok(landmark) -> bool:
    visibility = getattr(landmark, 'visibility', 1.0)
    presence = getattr(landmark, 'presence', 1.0)
    return visibility >= MIN_VISIBILITY and presence >= MIN_PRESENCE


def point_inside_safe_region(x: float, y: float, width: int, height: int) -> bool:
    return MAX_EDGE_MARGIN_PIXELS <= x <= (width - MAX_EDGE_MARGIN_PIXELS) and MAX_EDGE_MARGIN_PIXELS <= y <= (height - MAX_EDGE_MARGIN_PIXELS)


def distance(a: Tuple[float, float], b: Tuple[float, float]) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def select_arm_landmarks(pose_landmarks, side: str):
    if side == 'left':
        return pose_landmarks[11], pose_landmarks[13], pose_landmarks[15]
    return pose_landmarks[12], pose_landmarks[14], pose_landmarks[16]


def build_candidate(pose_landmarks, pose_index: int, side: str, width: int, height: int) -> Optional[Candidate]:
    shoulder_lm, elbow_lm, wrist_lm = select_arm_landmarks(pose_landmarks, side)
    if not (landmark_quality_ok(shoulder_lm) and landmark_quality_ok(elbow_lm) and landmark_quality_ok(wrist_lm)):
        return None
    shoulder_xy = get_landmark_xy(shoulder_lm, width, height)
    elbow_xy = get_landmark_xy(elbow_lm, width, height)
    wrist_xy = get_landmark_xy(wrist_lm, width, height)
    if not (point_inside_safe_region(*shoulder_xy, width, height) and point_inside_safe_region(*elbow_xy, width, height) and point_inside_safe_region(*wrist_xy, width, height)):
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
    visibility_score = (getattr(shoulder_lm, 'visibility', 1.0) + getattr(elbow_lm, 'visibility', 1.0) + getattr(wrist_lm, 'visibility', 1.0)) / 3.0
    raise_strength = ((ey - wy) + (sy - ey)) / 2.0
    normalized_raise = min(1.0, max(0.0, raise_strength / 120.0))
    score = (0.65 * visibility_score) + (0.35 * normalized_raise)
    return Candidate(side=side, score=score, center_x=center_x, center_y=center_y, shoulder_xy=shoulder_xy, elbow_xy=elbow_xy, wrist_xy=wrist_xy, pose_index=pose_index)


def first_valid_candidate(result, width: int, height: int) -> Optional[Candidate]:
    if not result.pose_landmarks:
        return None
    best = None
    for pose_index, pose_landmarks in enumerate(result.pose_landmarks):
        for side in ('left', 'right'):
            cand = build_candidate(pose_landmarks, pose_index, side, width, height)
            if cand is None:
                continue
            if best is None or cand.score > best.score:
                best = cand
    return best


def detect_hand_for_window(landmarker, camera_reader: PepperCameraReader, seconds: float, timestamp_ms: int, allow_latch: bool) -> tuple[bool, int]:
    """
    Keep gesture processing active for the whole patrol run.
    Positives are only latched when allow_latch=True, but frames are still processed
    outside the scan windows so the detector stays warm and timestamps remain valid.
    Returns (detected, latest_timestamp_ms).
    """
    deadline = time.time() + seconds
    detected = False
    last_ts = timestamp_ms
    while time.time() < deadline:
        frame = camera_reader.read()
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame.copy())

        next_ts = int(time.monotonic() * 1000)
        if next_ts <= last_ts:
            next_ts = last_ts + 1
        last_ts = next_ts

        result = landmarker.detect_for_video(mp_image, last_ts)
        height, width = frame.shape[:2]
        candidate = first_valid_candidate(result, width, height)
        if candidate is not None and allow_latch:
            detected = True
            break
    return detected, last_ts


def patrol_student(start_location: str, requested_student_id: str | None = None) -> dict:
    location = return_to_board_if_needed(start_location)
    write_state(hand_found=False, latched_student=None, location=location, current_head_yaw_deg=0.0, current_sector=None)

    if not MODEL_PATH.exists():
        raise RuntimeError('Missing pose model: {}'.format(MODEL_PATH))

    run_bridge_action('nod_head', angle_deg=0, speed=0.2)
    move_head(START_ANGLE_DEG)
    time.sleep(TRANSITION_SECONDS)
    move_head(PREP_LEFT_ANGLE_DEG)
    write_state(current_sector=None)
    time.sleep(TRANSITION_SECONDS)

    camera_reader = PepperCameraReader(
        python35_path=PYTHON35_PATH,
        camera_bridge_path=QI_CAMERA_BRIDGE_PATH,
        camera=PEPPER_CAMERA_INDEX,
        resolution=PEPPER_RESOLUTION,
        colorspace=PEPPER_COLORSPACE,
        fps=PEPPER_FPS,
    )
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

    latched_student = None
    timestamp_ms = 0
    try:
        camera_reader.start()
        with vision.PoseLandmarker.create_from_options(options) as landmarker:
            sector_steps = [
                ('studentA', SECTOR_A_END_DEG),
                ('studentB', SECTOR_B_END_DEG),
                ('studentC', SECTOR_C_END_DEG),
            ]

            # One patrol invocation performs exactly one full sweep cycle.
            # That gives the app daemon a chance to interrupt between sweeps
            # for queued broadcasts when no hand was latched.
            write_state(current_sector=None, current_head_yaw_deg=PREP_LEFT_ANGLE_DEG)
            detected, timestamp_ms = detect_hand_for_window(
                landmarker, camera_reader, TRANSITION_SECONDS, timestamp_ms, allow_latch=False
            )

            for sector_name, target_angle_deg in sector_steps:
                move_head(target_angle_deg)
                write_state(current_sector=sector_name, current_head_yaw_deg=target_angle_deg)
                detected, timestamp_ms = detect_hand_for_window(
                    landmarker, camera_reader, SCAN_SETTLE_SECONDS, timestamp_ms, allow_latch=(latched_student is None)
                )
                if detected and latched_student is None:
                    latched_student = sector_name
                    write_state(
                        hand_found=True,
                        latched_student=latched_student,
                        current_head_yaw_deg=target_angle_deg,
                        current_sector=sector_name,
                    )

            move_head(END_CENTER_ANGLE_DEG)
            write_state(current_sector=None, current_head_yaw_deg=END_CENTER_ANGLE_DEG)
            detected, timestamp_ms = detect_hand_for_window(
                landmarker, camera_reader, TRANSITION_SECONDS, timestamp_ms, allow_latch=False
            )
    finally:
        camera_reader.stop()

    if latched_student is None:
        write_state(hand_found=False, latched_student=None, location='board', current_sector=None)
        return {
            'ok': True,
            'signal': 'sweep-complete',
            'mode': 'patrol',
            'student_id': 0,
            'location': 'board',
            'latched_student': None,
        }

    run_bridge_action(MOVE_ACTIONS[latched_student])
    write_state(hand_found=False, latched_student=None, location=latched_student, current_sector=None)
    return {
        'ok': True,
        'signal': 'nav-complete',
        'mode': 'patrol',
        'student_id': STUDENT_LABELS[latched_student],
        'location': latched_student,
        'latched_student': latched_student,
    }


def patrol_projector(start_location: str) -> dict:
    location = return_to_board_if_needed(start_location)
    write_state(hand_found=False, latched_student=None, location='board', current_head_yaw_deg=0.0, current_sector=None)
    return {
        'ok': True,
        'signal': 'nav-complete',
        'mode': 'patrol',
        'student_id': 0,
        'location': 'board',
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['patrol', 'status'], required=True)
    parser.add_argument('--student', default='0')
    parser.add_argument('--projector', default='0')
    parser.add_argument('--student-id', default='Student 1')
    parser.add_argument('--location', default='board')
    args = parser.parse_args()

    if args.mode == 'status':
        print(json.dumps(read_state()), flush=True)
        return

    student = args.student == '1'
    projector = args.projector == '1'
    print('[Nav-SysController] Starting patrol student={} projector={} location={}'.format(student, projector, args.location), flush=True)
    try:
        if student and not projector:
            result = patrol_student(args.location, args.student_id)
        elif projector and not student:
            result = patrol_projector(args.location)
        else:
            write_state(hand_found=False, latched_student=None, current_sector=None)
            result = {'ok': False, 'error': 'Invalid patrol flags', 'student_id': 0, 'location': args.location}
    except Exception as exc:
        write_state(hand_found=False, latched_student=None, current_sector=None)
        result = {'ok': False, 'error': str(exc), 'student_id': 0, 'location': args.location}
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
