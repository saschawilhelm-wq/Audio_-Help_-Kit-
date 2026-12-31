"""Local browser app: drop a file, get the report, click fix.

A small web server that listens on 127.0.0.1 only, so nothing leaves the
computer. Standard library only.

Because a browser does not reveal where a dropped file lives, the app works
on a copy in a temporary folder and offers the corrected file as a download
(maintainer decision). The original file is only read by the browser and is
never modified. The temporary folder is deleted when the app stops.
"""

from __future__ import annotations

import dataclasses
import json
import re
import shutil
import tempfile
import threading
import uuid
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

from . import __version__
from .measure import (
    FFMPEG_INSTALL_HINT_DE,
    FFMPEG_INSTALL_HINT_EN,
    FFmpegNotFoundError,
    Measurement,
    MeasurementError,
    find_ffmpeg,
)
from .normalize import NormalizeError, normalize
from .quality import examine
from .report import Report, build_report, worst_status
from .targets import Target, UnknownPlatformError, available_platforms, get_target

WEB_DIR = Path(__file__).resolve().parent / "web"
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.css": ("app.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
MAX_UPLOAD_BYTES = 4 * 1024**3
"""4 GB: about two hours of 24-bit stereo WAV at 48 kHz."""
CHUNK = 1024 * 1024
KEEP_UPLOADS = 3
"""Older uploads are deleted to keep the temporary folder small."""
CLIENT_HEADER = "X-Audio-Help-Kit"
"""Every API write must send this header. Browsers refuse to send custom headers to
another site without permission, so other websites can't drive the app."""
FILE_LEVEL_CHECKS = {"mono"}
_TOKEN_RE = re.compile(r"^[0-9a-f]{32}$")
_UNSAFE_CHARS = re.compile(r"[^\w.\- ()]+")


class ApiError(Exception):
    def __init__(self, status: HTTPStatus, code: str, message_en: str, message_de: str) -> None:
        super().__init__(message_en)
        self.status, self.code, self.message_en, self.message_de = status, code, message_en, message_de


def ffmpeg_available() -> bool:
    try:
        find_ffmpeg()
        find_ffmpeg("ffprobe")
    except FFmpegNotFoundError:
        return False
    return True


def safe_filename(raw: str) -> str:
    """Keep only the file name, without folders or odd characters."""
    name = Path(unquote(raw or "").replace("\\", "/")).name.strip()
    name = _UNSAFE_CHARS.sub("_", name).strip(" .")
    return name[:150]


def target_dict(target: Target) -> dict:
    return {
        "key": target.key,
        "name": target.name,
        "lufs": target.lufs,
        "true_peak": target.true_peak,
        "verified": target.verified,
    }


def report_dict(report: Report) -> dict:
    return {
        "platform": target_dict(report.target),
        "status": report.status,
        "checks": [dataclasses.asdict(c) for c in report.checks if c.check not in FILE_LEVEL_CHECKS],
    }


def file_notes(report: Report) -> list[dict]:
    return [dataclasses.asdict(c) for c in report.checks if c.check in FILE_LEVEL_CHECKS]


def measurement_dict(m: Measurement) -> dict:
    return dataclasses.asdict(m)


@dataclasses.dataclass
class Upload:
    folder: Path
    path: Path
    measurement: Measurement
    output: Path | None = None


class AppServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int = 0) -> None:
        super().__init__(("127.0.0.1", port), Handler)
        self.workdir = Path(tempfile.mkdtemp(prefix="audio-help-kit-"))
        self.uploads: dict[str, Upload] = {}
        self.lock = threading.Lock()

    @property
    def port(self) -> int:
        return self.server_address[1]

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/"

    def remember(self, token: str, upload: Upload) -> None:
        with self.lock:
            self.uploads[token] = upload
            while len(self.uploads) > KEEP_UPLOADS:
                old = next(iter(self.uploads))
                shutil.rmtree(self.uploads.pop(old).folder, ignore_errors=True)

    def get_upload(self, token: str) -> Upload:
        if not _TOKEN_RE.match(token or ""):
            raise ApiError(HTTPStatus.NOT_FOUND, "unknown_file", "Unknown file.", "Unbekannte Datei.")
        with self.lock:
            upload = self.uploads.get(token)
        if upload is None:
            raise ApiError(
                HTTPStatus.NOT_FOUND, "unknown_file",
                "This file is no longer available. Please drop it again.",
                "Diese Datei ist nicht mehr da. Zieh sie bitte noch einmal herein.",
            )
        return upload

    def server_close(self) -> None:
        super().server_close()
        shutil.rmtree(self.workdir, ignore_errors=True)


class Handler(BaseHTTPRequestHandler):
    server: AppServer
    server_version = f"AudioHelpKit/{__version__}"
    _unread = 0

    def log_message(self, format: str, *args) -> None:  # keep the terminal quiet
        pass

    # ---------- helpers
    def _host_ok(self) -> bool:
        """Only answer requests addressed to this server (blocks DNS rebinding)."""
        port = self.server.port
        return self.headers.get("Host", "") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        port = self.server.port
        return origin in (None, f"http://127.0.0.1:{port}", f"http://localhost:{port}")

    def _send(self, status: HTTPStatus, body: bytes, content_type: str, extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: HTTPStatus, data: dict | list) -> None:
        self._send(status, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

    def _error(self, err: ApiError) -> None:
        self._json(err.status, {"error": {"code": err.code, "message_en": err.message_en, "message_de": err.message_de}})

    def _read(self, n: int) -> bytes:
        data = self.rfile.read(min(n, self._unread))
        self._unread -= len(data)
        return data

    def _drain(self) -> None:
        """Read what is left of the request body before answering with an error, so the
        browser receives the message instead of a broken connection."""
        if 0 < self._unread <= MAX_UPLOAD_BYTES:
            while self._unread > 0 and self._read(CHUNK):
                pass
        elif self._unread > 0:
            self.close_connection = True

    def _guard(self, write: bool) -> None:
        if not self._host_ok():
            raise ApiError(HTTPStatus.FORBIDDEN, "forbidden", "Forbidden.", "Nicht erlaubt.")
        if write and (self.headers.get(CLIENT_HEADER) != "1" or not self._origin_ok()):
            raise ApiError(HTTPStatus.FORBIDDEN, "forbidden", "Forbidden.", "Nicht erlaubt.")

    def _targets(self, platform: str) -> list[Target]:
        try:
            if platform == "all":
                return [get_target(k) for k in available_platforms()]
            return [get_target(platform)]
        except UnknownPlatformError as exc:
            raise ApiError(HTTPStatus.BAD_REQUEST, "unknown_platform", exc.message_en, exc.message_de) from None

    def _require_ffmpeg(self) -> None:
        if not ffmpeg_available():
            raise ApiError(HTTPStatus.SERVICE_UNAVAILABLE, "ffmpeg_missing", FFMPEG_INSTALL_HINT_EN, FFMPEG_INSTALL_HINT_DE)

    def _dispatch(self, write: bool, routes: dict) -> None:
        try:
            self._guard(write)
            path = urlparse(self.path).path
            handler = routes.get(path)
            if handler is None and path.startswith("/api/download/") and not write:
                handler = self._download
            if handler is None:
                raise ApiError(HTTPStatus.NOT_FOUND, "not_found", "Not found.", "Nicht gefunden.")
            handler()
        except ApiError as err:
            self._drain()
            self._error(err)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # never show a traceback to a podcaster
            self._drain()
            self._error(ApiError(
                HTTPStatus.INTERNAL_SERVER_ERROR, "unexpected",
                f"Something unexpected went wrong: {exc}", f"Etwas Unerwartetes ist schiefgegangen: {exc}",
            ))

    # ---------- routes
    def do_GET(self) -> None:
        self._unread = 0
        routes = {p: self._static for p in STATIC_FILES}
        routes |= {"/index.html": self._static, "/api/status": self._status, "/api/platforms": self._platforms}
        self._dispatch(False, routes)

    def do_POST(self) -> None:
        try:
            self._unread = max(0, int(self.headers.get("Content-Length") or 0))
        except ValueError:
            self._unread = 0
        self._dispatch(True, {"/api/check": self._check, "/api/fix": self._fix})

    def _static(self) -> None:
        path = urlparse(self.path).path
        name, ctype = STATIC_FILES.get(path, STATIC_FILES["/"])
        self._send(HTTPStatus.OK, (WEB_DIR / name).read_bytes(), ctype)

    def _status(self) -> None:
        self._json(HTTPStatus.OK, {
            "version": __version__,
            "ffmpeg": ffmpeg_available(),
            "ffmpeg_hint_en": FFMPEG_INSTALL_HINT_EN,
            "ffmpeg_hint_de": FFMPEG_INSTALL_HINT_DE,
        })

    def _platforms(self) -> None:
        self._json(HTTPStatus.OK, [target_dict(get_target(k)) for k in available_platforms()])

    def _check(self) -> None:
        query = parse_qs(urlparse(self.path).query)
        targets = self._targets((query.get("platform") or ["spotify"])[0].lower())
        self._require_ffmpeg()

        name = safe_filename(self.headers.get("X-Filename", ""))
        if not name or not Path(name).suffix:
            raise ApiError(
                HTTPStatus.BAD_REQUEST, "bad_name",
                "The file needs a name with an ending such as .wav or .mp3.",
                "Die Datei braucht einen Namen mit Endung wie .wav oder .mp3.",
            )
        length = self._unread
        if length <= 0:
            raise ApiError(HTTPStatus.LENGTH_REQUIRED, "empty", "The file is empty.", "Die Datei ist leer.")
        if length > MAX_UPLOAD_BYTES:
            raise ApiError(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "too_large",
                "The file is larger than 4 GB.", "Die Datei ist größer als 4 GB.",
            )

        token = uuid.uuid4().hex
        folder = self.server.workdir / token
        folder.mkdir()
        path = folder / name
        try:
            remaining = length
            with path.open("wb") as out:
                while remaining:
                    chunk = self._read(min(CHUNK, remaining))
                    if not chunk:
                        raise ApiError(HTTPStatus.BAD_REQUEST, "incomplete", "The file arrived incomplete.", "Die Datei kam unvollständig an.")
                    out.write(chunk)
                    remaining -= len(chunk)
            measurement, quality = examine(path)
        except MeasurementError as exc:
            shutil.rmtree(folder, ignore_errors=True)
            raise ApiError(HTTPStatus.UNPROCESSABLE_ENTITY, "unreadable", exc.message_en, exc.message_de) from None
        except BaseException:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        self.server.remember(token, Upload(folder, path, measurement))

        reports = [build_report(measurement, t) for t in targets]
        self._json(HTTPStatus.OK, {
            "token": token,
            "file": name,
            "measurement": measurement_dict(measurement),
            "notes": file_notes(reports[0]),
            "recording": {"status": worst_status(quality), "checks": [dataclasses.asdict(c) for c in quality]},
            "reports": [report_dict(r) for r in reports],
        })

    def _fix(self) -> None:
        try:
            body = json.loads(self._read(10_000) or b"{}")
        except json.JSONDecodeError:
            raise ApiError(HTTPStatus.BAD_REQUEST, "bad_request", "Bad request.", "Ungültige Anfrage.") from None
        if not isinstance(body, dict):
            raise ApiError(HTTPStatus.BAD_REQUEST, "bad_request", "Bad request.", "Ungültige Anfrage.")
        platform = str(body.get("platform", "")).lower()
        if platform == "all":
            raise ApiError(HTTPStatus.BAD_REQUEST, "one_platform", "Choose one platform to fix for.", "Wähle eine Plattform zum Korrigieren.")
        [target] = self._targets(platform)
        upload = self.server.get_upload(str(body.get("token", "")))
        self._require_ffmpeg()
        try:
            result = normalize(upload.path, target)
        except MeasurementError as exc:
            raise ApiError(HTTPStatus.UNPROCESSABLE_ENTITY, "unreadable", exc.message_en, exc.message_de) from None
        except NormalizeError as exc:
            raise ApiError(
                HTTPStatus.INTERNAL_SERVER_ERROR, "write_failed",
                f"The new file could not be written: {exc}", f"Die neue Datei konnte nicht geschrieben werden: {exc}",
            ) from None
        upload.output = result.output_path
        token = upload.folder.name
        self._json(HTTPStatus.OK, {
            "token": token,
            "before": report_dict(build_report(result.before, target)),
            "after": report_dict(build_report(result.after, target)),
            "before_measurement": measurement_dict(result.before),
            "after_measurement": measurement_dict(result.after),
            "gain_db": round(result.gain_db, 1),
            "limited": result.limited,
            "lossy_reencode": result.lossy_reencode,
            "reached_target": result.reached_target,
            "output_name": result.output_path.name,
            "download": f"/api/download/{token}",
        })

    def _download(self) -> None:
        token = urlparse(self.path).path.rsplit("/", 1)[-1]
        upload = self.server.get_upload(token)
        out = upload.output
        if out is None or not out.is_file():
            raise ApiError(HTTPStatus.NOT_FOUND, "no_output", "Nothing to download yet.", "Noch nichts zum Herunterladen.")
        size = out.stat().st_size
        ascii_name = out.name.encode("ascii", "replace").decode().replace("?", "_").replace('"', "_")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(size))
        self.send_header("Content-Disposition", f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(out.name)}")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with out.open("rb") as f:
            shutil.copyfileobj(f, self.wfile, CHUNK)


def run_app(port: int = 0, open_browser: bool = True, lang: str = "de") -> None:
    """Start the app and block until Ctrl+C."""
    server = AppServer(port)
    url = server.url + ("?lang=en" if lang == "en" else "")
    if lang == "en":
        print(f"Audio Help Kit is running at {url}\nOpen it in your browser. To stop, press Ctrl+C here.")
    else:
        print(f"Audio Help Kit läuft unter {url}\nÖffne die Adresse im Browser. Zum Beenden hier Strg+C drücken.")
    if open_browser:
        threading.Timer(0.5, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
