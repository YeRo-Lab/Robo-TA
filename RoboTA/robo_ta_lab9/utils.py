import re
import time
from typing import List

def now_ts() -> float:
    return time.time()

def ms_since(t0: float) -> int:
    return int((time.time() - t0) * 1000)

def sanitize_ascii(text: str) -> str:
    if not text:
        return ""
    text = re.sub(u"[^\u0000-\uFFFF]", "", text)
    text = text.replace("\u201c", "\"").replace("\u201d", "\"").replace("\u2019", "'").replace("\u2013", "-")
    return text.strip()

def clip(s: str, n: int) -> str:
    return s if len(s) <= n else s[: n - 3] + "..."

def cosine_sim(a: List[float], b: List[float]) -> float:
    import math
    dot = 0.0
    na = 0.0
    nb = 0.0
    for x, y in zip(a, b):
        dot += x * y
        na += x * x
        nb += y * y
    if na == 0 or nb == 0:
        return 0.0
    return dot / (math.sqrt(na) * math.sqrt(nb))
