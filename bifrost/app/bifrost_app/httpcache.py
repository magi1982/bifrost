"""0.50: send less over the Supervisor proxy (standard library only).

- gzip for text and JSON answers when the browser accepts it (`Accept-Encoding`).
- ETag + 304 for the UI page: the 900 KB page is sent again only when it changed.
- `/api/live` as a delta: the client names the version it has (`since`), the answer carries only what changed.

Nothing here keeps data per client: an ETag is a hash of the content, a delta is computed from versions that every
viewer of the app may see. Header values are cut and parsed strictly; bad values are ignored, never echoed.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import threading
from collections import OrderedDict
from pathlib import Path

GZIP_MIN = 1024  # smaller answers are not worth the work
GZIP_LEVEL = 6
HEADER_MAX = 1024  # longer Accept-Encoding / If-None-Match values are ignored
DELTA_KEEP = 8  # versions of /api/live kept to answer a delta (about 16 s at one poll every 2 s)
VERSION_RE = re.compile(r"^[0-9a-f]{16}$")
_TOKEN_RE = re.compile(r"^[A-Za-z0-9*-]{1,32}$")


def accepts_gzip(header: str | None) -> bool:
    """True when `Accept-Encoding` allows gzip (also `*`); `gzip;q=0` means no."""
    if not header or len(header) > HEADER_MAX:
        return False
    best = None
    for part in header.split(","):
        bits = [b.strip() for b in part.split(";")]
        name = bits[0].lower()
        if not _TOKEN_RE.match(name):
            continue
        q = 1.0
        for b in bits[1:]:
            if b.lower().startswith("q="):
                try:
                    q = float(b[2:])
                except ValueError:
                    q = 0.0
        if name == "gzip":
            return q > 0
        if name == "*":
            best = q > 0
    return bool(best)


def compressible(ctype: str) -> bool:
    return ctype.startswith("text/") or ctype in ("application/json", "application/javascript", "image/svg+xml")


def etag_of(data: bytes) -> str:
    return '"' + hashlib.sha256(data).hexdigest()[:32] + '"'


def etag_matches(header: str | None, etag: str) -> bool:
    """`If-None-Match` contains this ETag (strong or weak form) – a list of at most a few values."""
    if not header or len(header) > HEADER_MAX:
        return False
    for v in header.split(","):
        v = v.strip()
        if v.startswith("W/"):
            v = v[2:]
        if v == etag:
            return True
    return False


class StaticFile:
    """One file of the UI with its ETag and its gzip form, read again only when the file changes."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._key: tuple[int, int] | None = None
        self._lock = threading.Lock()
        self.data = b""
        self.gz = b""
        self.etag = ""

    def get(self) -> StaticFile:
        st = self.path.stat()
        key = (st.st_mtime_ns, st.st_size)
        with self._lock:
            if key != self._key:
                data = self.path.read_bytes()
                self.data, self.gz, self.etag, self._key = data, gzip.compress(data, GZIP_LEVEL, mtime=0), etag_of(data), key
        return self


# --- /api/live as a delta -------------------------------------------------------
def _diff(a: object, b: object, path: list, sets: list, dels: list) -> None:
    if isinstance(a, dict) and isinstance(b, dict):
        for k, v in b.items():
            if k not in a:
                sets.append([[*path, k], v])
            else:
                _diff(a[k], v, [*path, k], sets, dels)
        dels.extend([*path, k] for k in a if k not in b)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            _diff(x, y, [*path, i], sets, dels)
    elif a != b or type(a) is not type(b):
        sets.append([path, b])


def diff(a: object, b: object) -> tuple[list, list]:
    """Changes from a to b: `set` = [[path, value]], `del` = [path]. A list of another length is set as a whole."""
    sets: list = []
    dels: list = []
    _diff(a, b, [], sets, dels)
    return sets, dels


class LiveDelta:
    """Keeps the last versions of /api/live. `answer()` gives the full view or only its changes."""

    def __init__(self, keep: int = DELTA_KEEP) -> None:
        self.keep = keep
        self._lock = threading.Lock()
        self._versions: OrderedDict[str, object] = OrderedDict()

    def answer(self, view: dict, since: str | None) -> dict:
        body = json.dumps(view, ensure_ascii=False, default=str)
        canon = json.loads(body)  # the exact form the browser gets (keys as strings, dates as text)
        vid = hashlib.sha256(body.encode()).hexdigest()[:16]
        with self._lock:
            base = self._versions.get(since) if since and VERSION_RE.match(since) else None
            self._versions[vid] = canon
            self._versions.move_to_end(vid)
            while len(self._versions) > self.keep:
                self._versions.popitem(last=False)
        if base is not None:
            sets, dels = diff(base, canon)
            patch = {"_delta": 1, "base": since, "_v": vid, "set": sets, "del": dels}
            if len(json.dumps(patch, ensure_ascii=False, default=str)) < len(body):
                return patch
        return {**canon, "_v": vid} if isinstance(canon, dict) else canon
