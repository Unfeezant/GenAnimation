"""Zero-dependency local HTTP server for the GenAnimation retro CRT pipeline monitor.

Usage:
  python shared/monitor/server.py --port 8787 --open
"""

from __future__ import annotations

import argparse
import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MONITOR_DIR = Path(__file__).resolve().parent
INDEX_HTML = MONITOR_DIR / "index.html"
if str(MONITOR_DIR) not in sys.path:
    sys.path.insert(0, str(MONITOR_DIR))

from status import read_status, set_status  # noqa: E402


class MonitorHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        return  # Keep terminal output quiet

    def _send_json(self, payload: dict, code: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            body = INDEX_HTML.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/api/status":
            self._send_json(read_status())
            return
        self.send_error(404, "Not found")

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path != "/api/status":
            self.send_error(404, "Not found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            data = json.loads(raw.decode("utf-8"))
            updated = set_status(
                flow=str(data.get("flow", "all")),
                state=str(data.get("state", "running")),
                tool=str(data.get("tool", "")),
                task=str(data.get("task", "")),
                percent=float(data.get("percent", 0.0)),
                active_nodes=list(data.get("active_nodes", [])),
                done_nodes=list(data.get("done_nodes", [])),
                detail=str(data.get("detail", "")),
                reset_timer=bool(data.get("reset_timer", False)),
            )
            self._send_json(updated)
        except Exception as exc:
            self._send_json({"error": str(exc)}, code=400)


def main() -> None:
    parser = argparse.ArgumentParser(description="GenAnimation local retro CRT monitor server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--open", action="store_true", help="Open browser automatically")
    args = parser.parse_args()

    url = f"http://{args.host}:{args.port}"
    server = ThreadingHTTPServer((args.host, args.port), MonitorHandler)
    print(f"GenAnimation CRT Monitor running at {url}", flush=True)
    if args.open:
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
