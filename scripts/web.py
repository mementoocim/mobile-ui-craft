"""Shared by the other scripts, not a tool of its own: careful, anonymous requests to public pages."""

import http.client
import socket
import threading
import time
import urllib.error
import urllib.request


PATIENCE = 8                        # seconds for one silent answer
SMALLEST = 240                      # pixels on the short side that still let someone read a screen
FAILED = (OSError, http.client.HTTPException, ValueError, LookupError, TypeError)


def download(address, until, body=None, patience=PATIENCE, limit=15_000_000):
    """The answer in full, or an error once the time is up. A page that drips along counts as silent."""
    left = min(patience, until - time.monotonic())
    if left <= 0:
        raise TimeoutError
    result, begun, done = [], threading.Event(), threading.Event()
    headers = {"User-Agent": "design-reference-check/1.0",
               "Accept": "application/json, text/event-stream" if body else "text/html, application/json, image/webp, image/jpeg, image/png"}
    if body:
        headers["Content-Type"] = "application/json"

    def fetch():
        parts, size = [], 0
        with urllib.request.urlopen(urllib.request.Request(address, data=body, headers=headers), timeout=left) as answer:
            begun.set()
            while True:
                part = answer.read1(65536)
                if not part:
                    return b"".join(parts)
                parts.append(part)
                size += len(part)
                if time.monotonic() > until:
                    raise TimeoutError
                if size > limit:
                    raise ValueError("the answer is too large")

    def run():
        try:
            result.append(fetch())
        except Exception as problem:        # raised again below, in the thread that waits for it
            result.append(problem)
        begun.set()
        done.set()

    # In a thread that can be left behind: a slow name lookup and headers that drip along heed no timeout.
    threading.Thread(target=run, daemon=True).start()
    if not begun.wait(left) or not done.wait(max(0, until - time.monotonic())):
        raise TimeoutError
    if isinstance(result[0], Exception):
        raise result[0]
    return result[0]


def why(problem):
    if isinstance(problem, urllib.error.HTTPError):
        return f"the site answered {problem.code}"
    if isinstance(getattr(problem, "reason", problem), (TimeoutError, socket.timeout)):
        return "no answer in time"
    if isinstance(problem, (OSError, http.client.HTTPException)):
        return f"not reachable: {getattr(problem, 'reason', None) or problem or type(problem).__name__}"
    return "the answer was not readable"


def measure(data):
    """(kind, width, height) of a PNG, JPEG or WebP file, or None."""
    number = lambda at, count=2, order="big": int.from_bytes(data[at:at + count], order)     # noqa: E731
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return "png", number(16, 4), number(20, 4)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 25:
        if data[12:16] == b"VP8X":
            return "webp", number(24, 3, "little") + 1, number(27, 3, "little") + 1
        if data[12:16] == b"VP8 ":
            return "webp", number(26, 2, "little") & 0x3FFF, number(28, 2, "little") & 0x3FFF
        if data[12:16] == b"VP8L":
            bits = number(21, 4, "little")
            return "webp", (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    if data[:2] == b"\xff\xd8":
        at = 2
        while at + 9 <= len(data) and data[at] == 0xFF:
            if 0xC0 <= data[at + 1] <= 0xCF and data[at + 1] not in (0xC4, 0xC8, 0xCC):
                return "jpeg", number(at + 7), number(at + 5)
            at += 2 + number(at + 2)
    return None


def readable(shot):
    """Large enough to read, and not a logo or an app icon."""
    return bool(shot) and min(shot[1:]) >= SMALLEST and not 0.87 < shot[1] / shot[2] < 1.15
