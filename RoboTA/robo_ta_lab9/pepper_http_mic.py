from __future__ import annotations

import os
import tempfile
import wave
from dataclasses import dataclass
from typing import Optional

import numpy as np
import requests
from openai import OpenAI

from .config import OPENAI_API_KEY, PEPPER_AUDIO_URL, PEPPER_TRANSCRIBE_MODEL

SAMPLE_RATE = 16000
CHANNELS = 1
SAMPLE_WIDTH_BYTES = 2
FRAME_SIZE_SAMPLES = 480

NOISE_FLOOR_SECONDS = 0.6
MAX_WAIT_FOR_SPEECH_SECONDS = 8.0
MAX_UTTERANCE_SECONDS = 20.0
END_SILENCE_SECONDS = 1.0
PRE_ROLL_SECONDS = 0.35

START_THRESHOLD_MULTIPLIER = 3.0
END_THRESHOLD_MULTIPLIER = 1.8
MIN_ABSOLUTE_THRESHOLD = 180.0


@dataclass
class CaptureResult:
    transcript: str
    wav_path: Optional[str]
    sample_rate: int
    noise_floor: float
    start_threshold: float
    end_threshold: float
    duration_seconds: float


def rms_level(x: np.ndarray) -> float:
    if x.size == 0:
        return 0.0
    y = x.astype(np.float32)
    return float(np.sqrt(np.mean(y * y)))


def normalize_audio(audio: np.ndarray) -> np.ndarray:
    if audio.size == 0:
        return audio.astype(np.int16)
    x = audio.astype(np.float32)
    peak = float(np.max(np.abs(x)))
    if peak < 1.0:
        return audio.astype(np.int16)
    target_peak = 12000.0
    scale = min(target_peak / peak, 4.0)
    x = np.clip(x * scale, -32768, 32767)
    return x.astype(np.int16)


def write_wav(path: str, audio: np.ndarray, sample_rate: int) -> None:
    audio = np.asarray(audio, dtype=np.int16)
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH_BYTES)
        wf.setframerate(sample_rate)
        wf.writeframes(audio.tobytes())


def parse_content_type(content_type: str) -> tuple[int, int, int]:
    rate = SAMPLE_RATE
    channels = CHANNELS
    frame_size = FRAME_SIZE_SAMPLES
    if not content_type:
        return rate, channels, frame_size
    parts = [p.strip() for p in content_type.split(';')]
    for part in parts[1:]:
        if '=' not in part:
            continue
        key, value = [s.strip() for s in part.split('=', 1)]
        if key == 'rate':
            try:
                rate = int(value)
            except ValueError:
                pass
        elif key == 'channels':
            try:
                channels = int(value)
            except ValueError:
                pass
        elif key == 'frame_size':
            try:
                frame_size = int(value)
            except ValueError:
                pass
    return rate, channels, frame_size


class PepperHTTPTranscriber:
    def __init__(self, audio_url: str = PEPPER_AUDIO_URL, transcribe_model: str = PEPPER_TRANSCRIBE_MODEL, api_key: Optional[str] = None):
        self.audio_url = audio_url
        self.transcribe_model = transcribe_model
        self.api_key = api_key or OPENAI_API_KEY or os.environ.get('OPENAI_API_KEY')
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    def _require_client(self) -> None:
        if self.client is None:
            raise RuntimeError('Missing OpenAI API key for transcription.')

    def capture_one_turn(self) -> tuple[np.ndarray, int, float, float, float]:
        with requests.get(self.audio_url, stream=True, timeout=10) as resp:
            resp.raise_for_status()
            content_type = resp.headers.get('Content-Type', '')
            sample_rate, channels, frame_size = parse_content_type(content_type)
            if channels != 1:
                raise RuntimeError(f'Expected mono Pepper audio stream, got channels={channels}.')
            chunk_bytes = frame_size * SAMPLE_WIDTH_BYTES
            block_duration = float(frame_size) / float(sample_rate)
            noise_blocks = max(1, int(NOISE_FLOOR_SECONDS / block_duration))
            max_wait_blocks = max(1, int(MAX_WAIT_FOR_SPEECH_SECONDS / block_duration))
            max_utterance_blocks = max(1, int(MAX_UTTERANCE_SECONDS / block_duration))
            end_silence_blocks = max(1, int(END_SILENCE_SECONDS / block_duration))
            pre_roll_blocks = max(1, int(PRE_ROLL_SECONDS / block_duration))
            block_iter = resp.iter_content(chunk_size=chunk_bytes)

            def next_block() -> np.ndarray:
                while True:
                    chunk = next(block_iter)
                    if chunk:
                        break
                if len(chunk) % 2 != 0:
                    chunk = chunk[:-1]
                return np.frombuffer(chunk, dtype='<i2').astype(np.int16)

            pre_roll: list[np.ndarray] = []
            noise_levels = []
            for _ in range(noise_blocks):
                block = next_block()
                pre_roll.append(block)
                if len(pre_roll) > pre_roll_blocks:
                    pre_roll.pop(0)
                noise_levels.append(rms_level(block))

            noise_floor = max(float(np.mean(noise_levels)), 1.0)
            start_threshold = max(MIN_ABSOLUTE_THRESHOLD, noise_floor * START_THRESHOLD_MULTIPLIER)
            end_threshold = max(MIN_ABSOLUTE_THRESHOLD * 0.75, noise_floor * END_THRESHOLD_MULTIPLIER)

            speech_started = False
            recorded_blocks: list[np.ndarray] = []
            for _ in range(max_wait_blocks):
                block = next_block()
                level = rms_level(block)
                pre_roll.append(block)
                if len(pre_roll) > pre_roll_blocks:
                    pre_roll.pop(0)
                if level >= start_threshold:
                    speech_started = True
                    recorded_blocks.extend(pre_roll)
                    recorded_blocks.append(block)
                    break
            if not speech_started:
                raise RuntimeError('No speech detected from Pepper audio stream.')

            silent_run = 0
            utterance_blocks = 1
            while utterance_blocks < max_utterance_blocks:
                block = next_block()
                level = rms_level(block)
                recorded_blocks.append(block)
                utterance_blocks += 1
                if level < end_threshold:
                    silent_run += 1
                else:
                    silent_run = 0
                if silent_run >= end_silence_blocks:
                    break
            audio = np.concatenate(recorded_blocks, axis=0).astype(np.int16)
            audio = normalize_audio(audio)
            return audio, sample_rate, noise_floor, start_threshold, end_threshold

    def transcribe_audio_file(self, wav_path: str) -> str:
        self._require_client()
        with open(wav_path, 'rb') as f:
            result = self.client.audio.transcriptions.create(model=self.transcribe_model, file=f)
        return (result.text or '').strip()

    def get_one_transcript(self, keep_wav: bool = False, on_listening_start=None, on_processing_start=None) -> CaptureResult:
        if on_listening_start:
            on_listening_start()
        audio, sample_rate, noise_floor, start_threshold, end_threshold = self.capture_one_turn()
        fd, wav_path = tempfile.mkstemp(suffix='.wav', prefix='pepper_http_')
        os.close(fd)
        write_wav(wav_path, audio, sample_rate)
        duration_seconds = float(audio.shape[0]) / float(sample_rate)
        if on_processing_start:
            on_processing_start()
        try:
            transcript = self.transcribe_audio_file(wav_path)
        finally:
            if not keep_wav:
                try:
                    os.remove(wav_path)
                    wav_path = None
                except OSError:
                    pass
        return CaptureResult(transcript=transcript, wav_path=wav_path, sample_rate=sample_rate, noise_floor=noise_floor, start_threshold=start_threshold, end_threshold=end_threshold, duration_seconds=duration_seconds)


def get_pepper_http_transcript(on_listening_start=None, on_processing_start=None) -> str:
    return PepperHTTPTranscriber().get_one_transcript(keep_wav=False, on_listening_start=on_listening_start, on_processing_start=on_processing_start).transcript
