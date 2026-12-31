import hashlib
import http.client
import json
import threading
from urllib.parse import quote

import pytest

from audio_help_kit import webapp
from audio_help_kit.measure import measure


@pytest.fixture
def server():
    srv = webapp.AppServer(0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv
    srv.shutdown()
    srv.server_close()


def request(srv, method, path, body=None, headers=None, host=None, client_header=True):
    conn = http.client.HTTPConnection("127.0.0.1", srv.port, timeout=60)
    h = {"Host": host or f"127.0.0.1:{srv.port}"}
    if client_header:
        h[webapp.CLIENT_HEADER] = "1"
    h.update(headers or {})
    conn.request(method, path, body=body, headers=h)
    res = conn.getresponse()
    data = res.read()
    conn.close()
    return res, data


def upload(srv, path, platform="spotify", name=None):
    res, data = request(
        srv, "POST", f"/api/check?platform={platform}", body=path.read_bytes(),
        headers={"X-Filename": quote(name or path.name), "Content-Type": "application/octet-stream"},
    )
    return res, json.loads(data)


def test_index_is_served_with_strict_headers(server):
    res, data = request(server, "GET", "/", client_header=False)
    assert res.status == 200
    assert b"Audio Help Kit" in data
    assert "default-src 'self'" in res.getheader("Content-Security-Policy")
    for asset in ("/app.css", "/app.js"):
        assert request(server, "GET", asset, client_header=False)[0].status == 200


def test_status_and_platforms(server):
    res, data = request(server, "GET", "/api/status", client_header=False)
    assert json.loads(data)["ffmpeg"] is True
    res, data = request(server, "GET", "/api/platforms", client_header=False)
    keys = [p["key"] for p in json.loads(data)]
    assert keys == ["spotify", "apple_podcasts", "youtube", "amazon_music", "deezer"]


def test_foreign_host_is_rejected(server):
    res, _ = request(server, "GET", "/api/status", host="evil.example")
    assert res.status == 403


def test_writes_need_client_header_and_own_origin(server, sine_wav):
    body = sine_wav(-20.0).read_bytes()
    res, _ = request(server, "POST", "/api/check", body=body, headers={"X-Filename": "a.wav"}, client_header=False)
    assert res.status == 403
    res, _ = request(server, "POST", "/api/check", body=body, headers={"X-Filename": "a.wav", "Origin": "https://evil.example"})
    assert res.status == 403


def test_check_returns_plain_language_report(server, sine_wav):
    src = sine_wav(-20.0)
    original = hashlib.sha256(src.read_bytes()).hexdigest()
    res, data = upload(server, src)
    assert res.status == 200
    assert data["measurement"]["integrated_lufs"] == pytest.approx(-20.0, abs=0.5)
    [report] = data["reports"]
    assert report["platform"]["key"] == "spotify" and report["status"] == "problem"
    loudness = report["checks"][0]
    assert {"status", "value", "target", "message_de", "message_en", "recommendation_de", "recommendation_en"} <= loudness.keys()
    assert "etwa 6 dB lauter" in loudness["recommendation_de"]
    assert data["recording"]["status"] in ("ok", "warning", "problem")
    assert {"noise", "clipping", "dropouts", "silence"} <= {c["check"] for c in data["recording"]["checks"]}
    assert hashlib.sha256(src.read_bytes()).hexdigest() == original


def test_check_all_platforms_and_mono_note(server, sine_wav):
    res, data = upload(server, sine_wav(-20.0, channels=1), platform="all")
    assert res.status == 200
    assert len(data["reports"]) == 5
    assert [n["check"] for n in data["notes"]] == ["mono"]
    assert all(c["check"] != "mono" for r in data["reports"] for c in r["checks"])


def test_fix_and_download(server, sine_wav):
    _, checked = upload(server, sine_wav(-20.0), name="Folge 12.wav")
    res, data = request(server, "POST", "/api/fix", body=json.dumps({"token": checked["token"], "platform": "apple_podcasts"}),
                        headers={"Content-Type": "application/json"})
    fixed = json.loads(data)
    assert res.status == 200, fixed
    assert fixed["after"]["status"] == "ok" and fixed["reached_target"]
    assert fixed["output_name"] == "Folge 12_normalized.wav"
    assert fixed["gain_db"] == pytest.approx(4.0, abs=0.5)

    res, body = request(server, "GET", fixed["download"], client_header=False)
    assert res.status == 200
    assert "Folge%2012_normalized.wav" in res.getheader("Content-Disposition")
    out = server.workdir / "downloaded.wav"
    out.write_bytes(body)
    assert measure(out).integrated_lufs == pytest.approx(-16.0, abs=0.5)


def test_fix_needs_one_platform_and_known_file(server, sine_wav):
    _, checked = upload(server, sine_wav(-20.0))
    res, _ = request(server, "POST", "/api/fix", body=json.dumps({"token": checked["token"], "platform": "all"}))
    assert res.status == 400
    res, data = request(server, "POST", "/api/fix", body=json.dumps({"token": "0" * 32, "platform": "spotify"}))
    assert res.status == 404 and "noch einmal" in json.loads(data)["error"]["message_de"]
    res, _ = request(server, "POST", "/api/fix", body=b"[1, 2]")
    assert res.status == 400
    res, _ = request(server, "GET", "/api/download/..%2F..%2Fetc", client_header=False)
    assert res.status == 404


def test_unreadable_file_gives_bilingual_error(server, tmp_path):
    bad = tmp_path / "not-audio.mp3"
    bad.write_text("hello")
    res, data = upload(server, bad)
    assert res.status == 422
    assert data["error"]["message_de"] and data["error"]["message_en"]


def test_file_name_without_ending_is_rejected(server, sine_wav):
    res, data = upload(server, sine_wav(-20.0), name="episode")
    assert res.status == 400 and data["error"]["code"] == "bad_name"


def test_missing_ffmpeg(server, sine_wav, monkeypatch):
    monkeypatch.setattr(webapp, "ffmpeg_available", lambda: False)
    res, data = upload(server, sine_wav(-20.0))
    assert res.status == 503 and data["error"]["code"] == "ffmpeg_missing"


@pytest.mark.parametrize("raw, expected", [
    ("../../etc/passwd.wav", "passwd.wav"),
    ("C:%5CUsers%5Cme%5CFolge%201.mp3", "Folge 1.mp3"),
    ("Müller & Co.wav", "Müller _ Co.wav"),
    ("...", ""),
])
def test_safe_filename(raw, expected):
    assert webapp.safe_filename(raw) == expected


def test_old_uploads_and_temp_folder_are_cleaned_up(sine_wav):
    srv = webapp.AppServer(0)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        src = sine_wav(-20.0, seconds=2)
        for _ in range(webapp.KEEP_UPLOADS + 2):
            upload(srv, src)
        assert len(list(srv.workdir.iterdir())) == webapp.KEEP_UPLOADS
    finally:
        srv.shutdown()
        srv.server_close()
    assert not srv.workdir.exists()
