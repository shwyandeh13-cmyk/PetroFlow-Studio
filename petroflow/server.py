"""Local web UI with same-origin JSON API; no external service or accounts."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from .study import default_study, run_study
from .validation import benchmarks, compare_external
from .io import case_from_dict

WEB = Path(__file__).resolve().parent.parent / "web"


class Handler(BaseHTTPRequestHandler):
    def send_data(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'",
        )
        self.end_headers()
        self.wfile.write(data)

    def json_data(self, payload, status=200):
        self.send_data(
            json.dumps(payload, allow_nan=False).encode(),
            "application/json; charset=utf-8",
            status,
        )

    def do_GET(self):
        files = {"/": "index.html", "/style.css": "style.css", "/app.js": "app.js"}
        if self.path in files:
            types = {
                "/": "text/html",
                "/style.css": "text/css",
                "/app.js": "application/javascript",
            }
            self.send_data(
                (WEB / files[self.path]).read_bytes(),
                types[self.path] + "; charset=utf-8",
            )
        elif self.path == "/api/defaults":
            self.json_data(default_study())
        elif self.path == "/api/validation":
            self.json_data(benchmarks())
        else:
            self.json_data({"error": "Not found."}, 404)

    def do_POST(self):
        if self.path not in ("/api/run", "/api/compare"):
            return self.json_data({"error": "Not found."}, 404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1_000_000:
                return self.json_data({"error": "Invalid or oversized request."}, 413)
            data = json.loads(self.rfile.read(length))
            # Bound expensive operations for the local interactive application.
            case = case_from_dict(data["case"])
            if len(case.segments) * case.steps_per_segment > 3000:
                raise ValueError(
                    "Interactive limit: at most 3000 pipe substeps across the route."
                )
            if self.path == "/api/run":
                payload = run_study(data)
            else:
                payload = compare_external(case, data["reference_outlet_bar"])
            self.json_data(payload)
        except (
            ValueError,
            TypeError,
            KeyError,
            OverflowError,
            ZeroDivisionError,
        ) as exc:
            self.json_data({"error": str(exc)}, 400)

    def log_message(self, format, *args):
        print(f"[PetroFlow] {format % args}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args(argv)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"PetroFlow Studio - http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
