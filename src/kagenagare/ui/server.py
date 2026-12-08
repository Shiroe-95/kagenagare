"""Tiny loopback HTTP server that reuses the same engine as the CLI.

Security model: binds to 127.0.0.1 only, validates the Host header (blocks DNS
rebinding) and Origin (blocks cross-site POSTs), caps body size, serves a strict
CSP and makes no outbound network calls. The UI never calls the LLM.
"""

from __future__ import annotations

import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from urllib.parse import parse_qs, urlsplit

from ..classify import diagnose
from ..connectors import normalize
from ..i18n import localize, translate_diagnosis
from ..report import FORMATS, to_json

MAX_BODY = 5 * 1024 * 1024
HOST = "127.0.0.1"

_STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/logo.svg": ("logo.svg", "image/svg+xml"),
    "/examples/aws.json": ("examples/aws.json", "application/json"),
    "/examples/azure.json": ("examples/azure.json", "application/json"),
    "/examples/gcp.json": ("examples/gcp.json", "application/json"),
}

_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
    "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def _read_static(name: str) -> bytes:
    return (resources.files("kagenagare.ui") / "static" / name).read_bytes()


class Handler(BaseHTTPRequestHandler):
    server_version = "kagenagare"
    sys_version = ""

    def log_message(self, format: str, *args: object) -> None:
        return

    # -- helpers -------------------------------------------------------------
    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", _CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: object) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _host_ok(self) -> bool:
        return self.headers.get("Host", "") in self.server.allowed_hosts  # type: ignore[attr-defined]

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        return origin in {f"http://{h}" for h in self.server.allowed_hosts}  # type: ignore[attr-defined]

    # -- routes --------------------------------------------------------------
    def do_GET(self) -> None:
        if not self._host_ok():
            return self._json(403, {"error": "forbidden host"})
        route = _STATIC.get(self.path.split("?", 1)[0])
        if route is None:
            return self._json(404, {"error": "not found"})
        self._send(200, _read_static(route[0]), route[1])

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.close_connection = True
            return self._json(400, {"error": "bad Content-Length"})
        if length <= 0 or length > MAX_BODY:
            self.close_connection = True
            return self._json(413, {"error": f"body must be 1..{MAX_BODY} bytes"})
        # Always consume the (bounded) body first so early rejections do not reset the socket.
        raw = self.rfile.read(length)
        if not (self._host_ok() and self._origin_ok()):
            return self._json(403, {"error": "forbidden"})
        url = urlsplit(self.path)
        if url.path not in ("/api/diagnose", "/api/report"):
            return self._json(404, {"error": "not found"})
        query = parse_qs(url.query)
        lang = query.get("lang", ["en"])[0]
        if lang not in ("en", "es"):
            lang = "en"
        if "application/json" not in self.headers.get("Content-Type", ""):
            return self._json(415, {"error": "send application/json"})
        try:
            data = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self._json(400, {"error": "That file is not valid JSON."})
        try:
            events = normalize(data)
        except ValueError:
            return self._json(
                422,
                {
                    "error": (
                        "I could not recognise this file. Use the JSON from "
                        "`aws glue get-job-runs`, `az datafactory pipeline-run query-by-factory` "
                        "or `gcloud dataflow jobs describe`."
                    )
                },
            )
        if url.path == "/api/report":
            fmt = query.get("format", ["html"])[0]
            if fmt not in _REPORT_TYPES:
                return self._json(400, {"error": "unknown format"})
            text = FORMATS[fmt](localize([diagnose(e) for e in events], lang), lang)
            return self._send(200, text.encode("utf-8"), _REPORT_TYPES[fmt])
        body = to_json([diagnose(e) for e in events])  # redacted
        if lang == "es":
            body = json.dumps(
                [translate_diagnosis(d, lang) for d in json.loads(body)], ensure_ascii=False
            )
        self._send(200, body.encode(), "application/json")


_REPORT_TYPES = {
    "html": "text/html; charset=utf-8",
    "markdown": "text/markdown; charset=utf-8",
    "json": "application/json",
    "junit": "application/xml; charset=utf-8",
}


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allowed_hosts: frozenset[str]


def make_server(port: int = 8765) -> _Server:
    try:
        srv = _Server((HOST, port), Handler)
    except OSError:
        srv = _Server((HOST, 0), Handler)  # requested port busy -> any free port
    p = srv.server_address[1]
    srv.allowed_hosts = frozenset({f"{HOST}:{p}", f"localhost:{p}"})
    return srv


def run(port: int = 8765, open_browser: bool = True) -> int:
    srv = make_server(port)
    url = f"http://{HOST}:{srv.server_address[1]}/"
    print(f"Kagenagare is running at {url}  (Ctrl+C to stop)")
    print("Everything stays on this computer. Nothing is sent anywhere.")
    if open_browser:
        threading.Timer(0.4, webbrowser.open, args=(url,)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nBye.")
    finally:
        srv.server_close()
    return 0
