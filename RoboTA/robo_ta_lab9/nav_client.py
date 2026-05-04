
import json
import subprocess
import sys
import threading

from .config import NAV_SYS_PATH

_nav_lock = threading.Lock()
_active_proc = None
_active_kind = None


def _json_from_output(out: str) -> dict:
    lines = [ln for ln in (out or '').strip().splitlines() if ln.strip()]
    raw = lines[-1] if lines else '{}'
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError('Navigation output was not a JSON object.')
    return data


def _controller_cmd(*extra: str) -> list[str]:
    return [sys.executable, NAV_SYS_PATH, *extra]


def get_hand_found() -> bool:
    try:
        out = subprocess.check_output(_controller_cmd('--mode', 'status'), stderr=subprocess.STDOUT, text=True)
        data = _json_from_output(out)
        return bool(data.get('hand_found', False))
    except Exception as e:
        print('[NAV] status error:', e)
        return False


def get_nav_status() -> dict:
    try:
        out = subprocess.check_output(_controller_cmd('--mode', 'status'), stderr=subprocess.STDOUT, text=True)
        return _json_from_output(out)
    except Exception as e:
        return {'ok': False, 'error': str(e), 'hand_found': False}


def start_patrol(student: bool, projector: bool, student_id: str | None = None, location: str | None = None) -> bool:
    global _active_proc, _active_kind
    with _nav_lock:
        if _active_proc is not None:
            return False
        cmd = _controller_cmd(
            '--mode', 'patrol',
            '--student', '1' if student else '0',
            '--projector', '1' if projector else '0',
            '--location', location or 'board',
        )
        if student_id:
            cmd.extend(['--student-id', student_id])
        _active_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        _active_kind = 'patrol'
        return True


def wait_for_patrol_result() -> dict:
    global _active_proc, _active_kind
    with _nav_lock:
        proc = _active_proc
    if proc is None:
        return {'ok': False, 'error': 'No active patrol process.'}

    try:
        out, _ = proc.communicate()
        if proc.returncode not in (0, None):
            return {'ok': False, 'error': out or f'patrol exited {proc.returncode}'}
        try:
            return _json_from_output(out)
        except Exception as e:
            return {'ok': False, 'error': str(e), 'raw': out}
    finally:
        with _nav_lock:
            if _active_proc is proc:
                _active_proc = None
                _active_kind = None


def interrupt_active_patrol() -> bool:
    global _active_proc, _active_kind
    with _nav_lock:
        proc = _active_proc
        kind = _active_kind
        if proc is None or kind != 'patrol':
            return False
        _active_proc = None
        _active_kind = None

    try:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)
        return True
    except Exception:
        return False


def has_active_patrol() -> bool:
    with _nav_lock:
        return _active_proc is not None and _active_kind == 'patrol'
