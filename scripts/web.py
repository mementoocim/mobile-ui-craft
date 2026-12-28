"""Shared by the other scripts, not a tool of its own: careful, anonymous requests to public pages."""

from concurrent.futures import ThreadPoolExecutor
import http.client
import ipaddress
import socket
import threading
import time
import urllib.error
from urllib.parse import urlparse
import urllib.request


PATIENCE = 8                        # seconds for one silent answer
SMALLEST = 240                      # pixels on the short side that still let someone read a screen
NAMED = set()                       # hosts the user has named. They may lie in the user's own network
INSIDE = [ipaddress.ip_network(net) for net in ("0.0.0.0/8", "10.0.0.0/8", "127.0.0.0/8", "169.254.0.0/16", "172.16.0.0/12",
                                                "192.168.0.0/16", "::/127", "fc00::/7", "fe80::/10")]
FAILED = (OSError, http.client.HTTPException, ValueError, LookupError, TypeError)
CLOSED = "Nothing could be reached from here. If a sandbox blocks the network, ask for access and run the same command again."


def guard(address):
    """Another site says where its pictures are. That may not be a file, this computer or the network it is on."""
    parts, found = urlparse(address), []
    host = parts.hostname
    if parts.scheme in ("http", "https") and host:
        if host in NAMED:
            return
        proxy = parts.scheme in urllib.request.getproxies() and not urllib.request.proxy_bypass(host)
        try:                        # 127.1 is an address too, but Windows looks up nothing under it
            host = socket.inet_ntoa(socket.inet_aton(host))
        except OSError:
            pass
        try:
            found = socket.getaddrinfo(host, None, flags=socket.AI_NUMERICHOST if proxy else 0)
        except socket.gaierror:
            if proxy:               # a name, which the proxy looks up
                return
            raise
    places = [ipaddress.ip_address(one[4][0].split("%")[0]) for one in found]
    if not places or any((getattr(ip, "ipv4_mapped", None) or ip) in net for ip in places for net in INSIDE):
        raise PermissionError("an address inside this network")


class Redirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, answer, code, message, headers, address):
        guard(address)
        return super().redirect_request(request, answer, code, message, headers, address)


OPENER = urllib.request.build_opener(Redirects)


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
        guard(address)
        with OPENER.open(urllib.request.Request(address, data=body, headers=headers), timeout=left) as answer:
            begun.set()
            while True:
                part = answer.read1(65536)
                if not part:
                    if size < int(answer.headers.get("Content-Length") or 0):
                        raise ValueError("the answer broke off")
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


def fetch(addresses, seconds, good=bool, **more):
    """For each address its picture, None when the answer is no picture of that kind, or what went wrong."""
    until = time.monotonic() + seconds

    def one(address):
        try:
            data = download(address, until, **more)
            return data if good(measure(data)) else None
        except FAILED as problem:
            return problem
    with ThreadPoolExecutor(12) as pool:
        return list(pool.map(one, addresses))


def closed(answers):
    """True when no request got as far as a site, as in a sandbox without a network."""
    return bool(answers) and all(isinstance(one, (OSError, http.client.HTTPException)) and not isinstance(one, urllib.error.HTTPError)
                                 for one in answers)


def nothing(loaded, advice):
    """The last line of a search that has nothing to show: what it found did not come, or it found nothing."""
    failed = [one for one in loaded if isinstance(one, Exception)]
    return CLOSED if closed(loaded) else f"Pictures were found, but none could be loaded, {why(failed[0])}." if failed else advice


def line(text, most=80):
    """What someone wrote on another site, as part of one line in a list."""
    text = " ".join(str(text).split())
    return text if len(text) <= most else text[:most - 1] + "…"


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
