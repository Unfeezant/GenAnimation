"""Minimalist local HTTP server (127.0.0.1:8765) for live job progress & project history."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from studio.config import StudioConfig, load_config
from studio.runtime_state import detect_running_tools, read_active_job, scan_projects

_HTML_INDEX = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Animation Studio Dashboard</title>
  <style>
    body { font-family: system-ui, sans-serif; background: #111318; color: #e8ecf2; margin: 2rem; }
    .card { background: #1b1f28; border: 1px solid #2b3140; border-radius: 10px; padding: 1rem 1.25rem; margin-bottom: 1rem; }
    progress { width: 100%; height: 14px; }
    code { background: #262b38; padding: 2px 6px; border-radius: 4px; }
  </style>
</head>
<body>
  <h1>Animation Studio — Local Dashboard</h1>
  <div class="card">
    <h2>Active Job</h2>
    <p id="job-task">Loading...</p>
    <progress id="job-bar" value="0" max="100"></progress>
    <p id="job-meta"></p>
  </div>
  <div class="card">
    <h2>Connected Tools</h2>
    <ul id="tools"></ul>
  </div>
  <div class="card">
    <h2>Projects</h2>
    <ul id="projects"></ul>
  </div>
  <script>
    async function refresh() {
      const s = await (await fetch('/api/status')).json();
      const j = s.active_job || {};
      document.getElementById('job-task').textContent = (j.tool || 'None') + ' — ' + (j.task || 'Idle');
      document.getElementById('job-bar').value = j.percent || 0;
      document.getElementById('job-meta').textContent = `State: ${j.state} | ${j.percent || 0}% | Elapsed: ${j.elapsed_sec || 0}s | ETA: ${j.eta_sec ?? '—'}s`;
      document.getElementById('tools').innerHTML = (s.tools || []).map(t => `<li><b>${t.name}</b> (${t.status}) — ${t.task}</li>`).join('');
      const p = await (await fetch('/api/projects')).json();
      document.getElementById('projects').innerHTML = (p.projects || []).map(x => `<li><code>${x.episode_id}</code> — outputs: ${(x.outputs || []).join(', ') || 'none'}</li>`).join('') || '<li>No projects yet</li>';
    }
    refresh();
    setInterval(refresh, 2000);
  </script>
</body>
</html>
"""


def create_server(host: str = "127.0.0.1", port: int = 8765, cfg: StudioConfig | None = None) -> ThreadingHTTPServer:
    resolved_cfg = cfg or load_config()

    class StudioHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
            body = json.dumps(payload, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, html: str, status: int = 200) -> None:
            body = html.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/":
                self._send_html(_HTML_INDEX)
            elif self.path == "/api/status":
                self._send_json({
                    "active_job": read_active_job(resolved_cfg),
                    "tools": detect_running_tools(resolved_cfg),
                })
            elif self.path == "/api/projects":
                self._send_json({"projects": scan_projects(resolved_cfg)})
            else:
                self._send_json({"error": "Not found"}, status=404)

    return ThreadingHTTPServer((host, port), StudioHandler)


def serve_dashboard(host: str = "127.0.0.1", port: int = 8765) -> None:
    cfg = load_config()
    server = create_server(host=host, port=port, cfg=cfg)
    print(f"Studio dashboard running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
