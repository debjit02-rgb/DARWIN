"""Shared validation for the two bundled public experiments."""
import json
from collections import deque
from threading import Lock
from time import monotonic

from workbench import experiment

# Per-process throttle. This is not a distributed rate limit.
_recent = deque()
_lock = Lock()


def admit():
    with _lock:
        now = monotonic()
        while _recent and _recent[0] <= now - 60:
            _recent.popleft()
        if len(_recent) >= 90:
            return False
        _recent.append(now)
        return True


def evaluate(env, read):
    if env.get("CONTENT_TYPE", "").split(";")[0].strip().lower() != "application/json":
        return (415, {"error": "JSON required."})
    try:
        length = int(env.get("CONTENT_LENGTH") or "0")
        if not 0 < length <= 512:
            raise ValueError
        data = json.loads(read(length))
        if (not isinstance(data, dict) or set(data) - {"task", "limit", "use_fi"}
                or data.get("use_fi", False) is not False
                or data.get("task") not in ("release", "source")
                or type(data.get("limit")) is not int or data["limit"] not in (64, 128, 256)):
            raise ValueError
    except (TypeError, ValueError, RecursionError):
        return (400, {"error": "Invalid experiment settings."})
    if not admit():
        return (429, {"error": "Run limit reached. Try again in one minute."})
    try:
        return (200, experiment(data["task"], limit=data["limit"]))
    except Exception:
        return (500, {"error": "Experiment failed. Recorded runs remain available."})
