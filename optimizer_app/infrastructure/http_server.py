"""JSON API and static files on localhost. Translates HTTP to use cases and holds no logic of its own."""

import json
import re
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from simopt.domain.line import Setting

from optimizer_app.application.jobs import JobRunner
from optimizer_app.application.ports import RequestError
from optimizer_app.application.service import LineService, MeasureRequest, SearchRequest

TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".woff2": "font/woff2", ".svg": "image/svg+xml"}
MAX_BODY = 64 * 1024


def make_server(port: int, service: LineService, jobs: JobRunner, web: Path, *, info: Callable[[], dict],
                benchmark: Callable[[], dict]) -> ThreadingHTTPServer:
    static = {"/" + p.relative_to(web).as_posix(): p for p in web.rglob("*") if p.suffix in TYPES}
    static["/"] = web / "index.html"

    def current_job(query: dict) -> dict | None:
        job = jobs.current
        return None if job is None else job.snapshot(max(0, int(query.get("since", ["0"])[0])))

    def stop(_: dict) -> dict:
        if jobs.current is not None:
            jobs.current.stop()
        return {}

    gets = {
        "/api/info": lambda q: info(),
        "/api/tested": lambda q: service.tested(),
        "/api/setting": lambda q: service.inspect(_setting(q.get("s", [""])[0].split(","))),
        "/api/benchmark": lambda q: benchmark(),
        "/api/job": current_job,
        "/api/searches": lambda q: service.searches(),
        "/api/search": lambda q: service.search(q.get("id", [""])[0]),
    }
    posts = {
        "/api/measure": lambda b: service.start_measurement(
            MeasureRequest(**{**b, "setting": _setting(b.get("setting", []))})).snapshot(),
        "/api/search": lambda b: service.start_search(SearchRequest(**b)).snapshot(),
        "/api/stop": stop,
    }

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            url = urlsplit(self.path)
            if not self._local():
                return
            if url.path in gets:
                self._answer(lambda: gets[url.path](parse_qs(url.query)))
            elif url.path in static:
                self._send(200, static[url.path].read_bytes(), TYPES[static[url.path].suffix])
            else:
                self._json(404, {"error": {"code": "not_found", "detail": url.path}})

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                self.close_connection = True
                return self._json(413, {"error": {"code": "bad_request", "detail": "Body too large."}})
            body = self.rfile.read(length)
            if not self._local():
                return
            # A JSON content type cannot be sent by another website without a refused preflight request.
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self._json(415, {"error": {"code": "bad_request", "detail": "Send JSON."}})
            action = posts.get(self.path)
            if action is None:
                return self._json(404, {"error": {"code": "not_found", "detail": self.path}})
            self._answer(lambda: action(json.loads(body or b"{}")))

        def _local(self) -> bool:
            """Refuse other host names, so a website cannot reach the app through DNS rebinding."""
            if re.fullmatch(r"(localhost|127\.0\.0\.1)(:\d+)?", self.headers.get("Host", "")):
                return True
            self._json(403, {"error": {"code": "bad_request", "detail": "Local use only."}})
            return False

        def _answer(self, action) -> None:
            try:
                status, payload = 200, action()
            except RequestError as error:
                status, payload = 400, {"error": {"code": error.code, "detail": str(error)}}
            except (TypeError, ValueError, AttributeError) as error:
                status, payload = 400, {"error": {"code": "bad_request", "detail": str(error)}}
            self._json(status, payload)

        def _json(self, status: int, payload) -> None:
            self._send(status, json.dumps(payload).encode(), "application/json")

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def _setting(values) -> Setting:
    if not isinstance(values, list) or len(values) != len(Setting._fields):
        raise RequestError("bad_setting", "Give lot, B1, B2, B5 and B6.")
    return Setting(*map(int, values))
