"""0.50 P2 · Performance: gzip + ETag/304, /api/live delta, calm dashboard card."""

import gzip
import json
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from bifrost_app import httpcache
from bifrost_app.web import ThreadingHTTPServer, make_handler

ROOT = Path(__file__).resolve().parents[1]
CARD = ROOT / "custom_components" / "bifrost_bridge" / "frontend" / "bifrost-floor-card.js"
INDEX = ROOT / "bifrost" / "app" / "bifrost_app" / "static" / "index.html"


# --- header parsing -------------------------------------------------------------
@pytest.mark.parametrize(
    ("header", "ok"),
    [
        ("gzip, deflate, br", True),
        ("GZIP", True),
        ("br;q=1.0, gzip;q=0.5", True),
        ("gzip;q=0", False),
        ("gzip;q=0.0, *", False),
        ("*", True),
        ("*;q=0", False),
        ("deflate, br", False),
        ("gzip;q=abc", False),
        ("", False),
        (None, False),
        ("gzip," + "x" * 2000, False),
        ("<script>, gzip", True),
    ],
)
def test_accepts_gzip(header, ok):
    assert httpcache.accepts_gzip(header) is ok


def test_etag_matches():
    tag = httpcache.etag_of(b"hello")
    assert tag.startswith('"') and tag.endswith('"') and len(tag) == 34
    assert httpcache.etag_matches(tag, tag)
    assert httpcache.etag_matches("W/" + tag, tag)
    assert httpcache.etag_matches('"other", ' + tag, tag)
    assert not httpcache.etag_matches('"other"', tag)
    assert not httpcache.etag_matches("*", tag)
    assert not httpcache.etag_matches(None, tag)
    assert not httpcache.etag_matches(tag + "," + "x" * 2000, tag)


def test_compressible():
    assert httpcache.compressible("application/json")
    assert httpcache.compressible("text/html")
    assert not httpcache.compressible("image/png")


def test_static_file_reads_again_only_on_change(tmp_path):
    p = tmp_path / "page.html"
    p.write_text("<p>one</p>" * 200)
    f = httpcache.StaticFile(p)
    first = f.get().etag
    assert gzip.decompress(f.gz) == f.data
    assert f.get().etag == first
    p.write_text("<p>two</p>" * 300)
    assert f.get().etag != first
    assert b"two" in gzip.decompress(f.gz)


# --- delta ---------------------------------------------------------------------
def _apply(base, patch):
    out = json.loads(json.dumps(base))
    for path, val in patch["set"]:
        if not path:
            return val
        node = out
        for k in path[:-1]:
            node = node[k]
        node[path[-1]] = val
    for path in patch["del"]:
        node = out
        for k in path[:-1]:
            node = node[k]
        del node[path[-1]]
    return out


def test_diff_cases():
    a = {"x": 1, "y": {"z": [1, 2, 3]}, "gone": True, "lst": [1]}
    b = {"x": 2, "y": {"z": [1, 5, 3]}, "new": "n", "lst": [1, 2]}
    sets, dels = httpcache.diff(a, b)
    assert [["x"], 2] in sets and [["y", "z", 1], 5] in sets and [["new"], "n"] in sets
    assert [["lst"], [1, 2]] in sets  # other length: the whole list
    assert dels == [["gone"]]
    assert httpcache.diff(a, a) == ([], [])
    assert httpcache.diff({"v": 1}, {"v": True}) == ([[["v"], True]], [])  # type change counts


def _view(n, extra=None):
    v = {"now": n, "rooms": [{"id": f"room{i}", "label": "Example room", "people": i % 2} for i in range(60)]}
    v.update(extra or {})
    return v


def test_live_delta_full_then_patch():
    d = httpcache.LiveDelta()
    first = d.answer(_view(1), None)
    assert httpcache.VERSION_RE.match(first["_v"]) and "rooms" in first
    v2 = _view(2, {"rooms_extra": 1})
    patch = d.answer(v2, first["_v"])
    assert patch["_delta"] == 1 and patch["base"] == first["_v"]
    base = {k: v for k, v in first.items() if k != "_v"}
    assert _apply(base, patch) == v2
    assert len(json.dumps(patch)) < len(json.dumps(v2))


@pytest.mark.parametrize("since", [None, "", "ffffffffffffffff", "../../etc", "ABCDEF0123456789", "x" * 64])
def test_live_delta_unknown_since_gives_full(since):
    d = httpcache.LiveDelta()
    d.answer(_view(1), None)
    out = d.answer(_view(2), since)
    assert "_delta" not in out and out["now"] == 2 and httpcache.VERSION_RE.match(out["_v"])


def test_live_delta_keeps_versions_unchanged_and_limited():
    d = httpcache.LiveDelta(keep=3)
    first = d.answer(_view(1), None)
    assert "_v" not in d._versions[first["_v"]]  # the stored version is never changed
    for n in range(2, 6):
        d.answer(_view(n), None)
    assert len(d._versions) == 3
    assert "_delta" not in d.answer(_view(9), first["_v"])  # too old: full view


def test_live_delta_big_patch_falls_back_to_full():
    d = httpcache.LiveDelta()
    first = d.answer({"a": list(range(5))}, None)
    out = d.answer({"b": list(range(50))}, first["_v"])
    assert "_delta" not in out and out["b"] == list(range(50))


# --- web handler -----------------------------------------------------------------
class PerfService:
    def __init__(self):
        self.n = 0

    def status_view(self):
        return {"ok": True, "pad": "x" * 4000}

    def live_view(self):
        self.n += 1
        return _view(self.n)


def _server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(PerfService(), True))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def _get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:  # noqa: S310
            return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(), e.headers


def test_page_gzip_etag_304():
    httpd, base = _server()
    try:
        code, plain, h = _get(base + "/")
        assert code == 200 and h["ETag"] and h["Content-Encoding"] is None and b"<html" in plain.lower()
        assert h["Cache-Control"] == "private, no-cache" and h["Vary"] == "Accept-Encoding"
        code, gz, h2 = _get(base + "/", {"Accept-Encoding": "gzip"})
        assert code == 200 and h2["Content-Encoding"] == "gzip" and gzip.decompress(gz) == plain
        assert h2["ETag"] == h["ETag"] and len(gz) < len(plain) / 2
        code, body, h3 = _get(base + "/", {"If-None-Match": h["ETag"], "Accept-Encoding": "gzip"})
        assert code == 304 and body == b"" and h3["ETag"] == h["ETag"]
        assert _get(base + "/", {"If-None-Match": '"stale"'})[0] == 200
    finally:
        httpd.shutdown()


def test_api_json_gzip_and_no_store():
    httpd, base = _server()
    try:
        code, body, h = _get(base + "/api/status", {"Accept-Encoding": "gzip"})
        assert code == 200 and h["Content-Encoding"] == "gzip" and h["Cache-Control"] == "no-store"
        assert json.loads(gzip.decompress(body))["ok"] is True
        code, body, h = _get(base + "/api/status", {"Accept-Encoding": "gzip;q=0"})
        assert h["Content-Encoding"] is None and json.loads(body)["ok"] is True
    finally:
        httpd.shutdown()


def test_api_live_since():
    httpd, base = _server()
    try:
        _, body, _ = _get(base + "/api/live")
        full = json.loads(body)
        _, body, _ = _get(base + "/api/live?since=" + full["_v"])
        patch = json.loads(body)
        assert patch["_delta"] == 1 and patch["base"] == full["_v"] and patch["set"] == [[["now"], 2]]
        _, body, _ = _get(base + "/api/live?since=%3Cscript%3E")
        out = json.loads(body)
        assert "_delta" not in out and "<script>" not in body.decode()
    finally:
        httpd.shutdown()


# --- client code -------------------------------------------------------------------
def test_card_sleeps_when_calm():
    js = CARD.read_text()
    for snippet in ("IDLE_MS", "PROBE_DT", "_stopLoop()", "_idle()", "_wake()", "this._static"):
        assert snippet in js


def test_index_uses_live_delta():
    html = INDEX.read_text()
    for snippet in ("?since=", "function liveApply(", "function liveTouches(", "d._delta"):
        assert snippet in html
