"""Minimalist 3-page local web dashboard for Mythology Animation Studio.

Routes:
- /          -> Page 1: Live Tasks (running tools, active job loading bar & ETA)
- /glossary  -> Page 2: Glossary (reusable characters, stages, SFX, voice presets)
- /stories   -> Page 3: Stories (worked-on episodes, scene counts, rendered MP4s)
- /api/status, /api/glossary, /api/stories -> JSON endpoints
"""

from __future__ import annotations

import json
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from studio.config import StudioConfig, load_config
from studio.runtime_state import (
    detect_running_tools,
    load_glossary,
    read_active_job,
    scan_stories,
)

BASE_CSS = """
:root {
  --bg: #fafaf8;
  --surface: #ffffff;
  --border: #e6e5e0;
  --ink: #18181b;
  --muted: #6b7280;
  --accent: #0f766e;
  --amber: #b45309;
  --ok-bg: #ecfdf5;
  --ok-ink: #065f46;
  --run-bg: #eff6ff;
  --run-ink: #1d4ed8;
  --idle-bg: #f4f4f5;
  --idle-ink: #52525b;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}
header {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
}
.nav-wrap {
  max-width: 960px;
  margin: 0 auto;
  padding: 14px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.brand {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.01em;
}
nav {
  display: flex;
  gap: 8px;
}
nav a {
  text-decoration: none;
  color: var(--muted);
  font-size: 14px;
  font-weight: 500;
  padding: 6px 12px;
  border-radius: 6px;
  transition: background 0.15s, color 0.15s;
}
nav a:hover { color: var(--ink); background: #f3f3ef; }
nav a.active { color: var(--ink); background: #ecece6; font-weight: 600; }
main {
  max-width: 960px;
  margin: 0 auto;
  padding: 32px 24px 64px;
}
h1 {
  font-size: 22px;
  font-weight: 600;
  margin: 0 0 6px;
  letter-spacing: -0.02em;
}
.sub {
  color: var(--muted);
  font-size: 14px;
  margin: 0 0 24px;
}
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 20px 22px;
  margin-bottom: 16px;
}
.card-title {
  font-size: 13px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--muted);
  margin: 0 0 12px;
  font-weight: 600;
}
.bar-track {
  width: 100%;
  height: 10px;
  background: #eeeeea;
  border-radius: 999px;
  overflow: hidden;
  margin: 12px 0 10px;
}
.bar-fill {
  height: 100%;
  background: var(--accent);
  width: 0%;
  transition: width 0.35s ease;
}
.meta-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 12px;
  font-size: 13px;
  color: var(--muted);
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
}
th, td {
  text-align: left;
  padding: 10px 8px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
th {
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--muted);
  font-weight: 600;
}
tr:last-child td { border-bottom: none; }
.pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 500;
}
.pill-running { background: var(--run-bg); color: var(--run-ink); }
.pill-ready, .pill-rendered { background: var(--ok-bg); color: var(--ok-ink); }
.pill-idle, .pill-offline, .pill-draft { background: var(--idle-bg); color: var(--idle-ink); }
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
}
.item-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 16px 18px;
}
.item-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 8px;
}
.item-name { font-size: 15px; font-weight: 600; }
.mono { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 12px; color: var(--muted); }
ul.clean { margin: 8px 0 0; padding-left: 18px; font-size: 13px; color: var(--muted); }
.swatch-row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }
.swatch {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: var(--muted);
  background: #f6f6f3;
  padding: 2px 8px;
  border-radius: 5px;
}
.dot { width: 10px; height: 10px; border-radius: 50%; border: 1px solid rgba(0,0,0,0.15); }
"""


def _render_shell(title: str, active_nav: str, body_html: str) -> str:
    nav_items = [
        ("/", "Live Tasks", "tasks"),
        ("/glossary", "Glossary", "glossary"),
        ("/stories", "Stories", "stories"),
    ]
    nav_links = "\n".join(
        f'<a href="{href}" class="{"active" if key == active_nav else ""}">{label}</a>'
        for href, label, key in nav_items
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title} — Mythology Studio</title>
  <style>{BASE_CSS}</style>
</head>
<body>
  <header>
    <div class="nav-wrap">
      <div class="brand" id="studio-brand">Mythology Animation Studio</div>
      <nav>{nav_links}</nav>
    </div>
  </header>
  <main>{body_html}</main>
</body>
</html>"""


def render_tasks_page() -> str:
    body = """
<h1>Live Activity</h1>
<p class="sub">Real-time active task progress, estimated time left, and local tool status.</p>

<div class="card">
  <div class="card-title">Active Task</div>
  <div class="item-head">
    <div class="item-name" id="job-task">Checking...</div>
    <span class="pill pill-idle" id="job-state">idle</span>
  </div>
  <div class="mono" id="job-tool">Tool: —</div>
  <div class="bar-track"><div class="bar-fill" id="job-bar"></div></div>
  <div class="meta-row">
    <span id="job-pct">0%</span>
    <span id="job-eta">ETA: —</span>
  </div>
</div>

<div class="card">
  <div class="card-title">Local Tools</div>
  <table>
    <thead><tr><th>Tool</th><th>Role</th><th>Status</th><th>Current Activity</th></tr></thead>
    <tbody id="tools-body"><tr><td colspan="4" class="mono">Loading...</td></tr></tbody>
  </table>
</div>

<script>
function fmtSec(s) {
  if (s === null || s === undefined) return '—';
  s = Math.max(0, Math.round(s));
  const m = Math.floor(s / 60), r = s % 60;
  return m > 0 ? `${m}m ${r}s` : `${r}s`;
}
async function refresh() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    const job = data.active_job || {};
    document.getElementById('job-task').textContent = job.task || 'Idle';
    document.getElementById('job-tool').textContent = `Tool: ${job.tool || 'None'}` + (job.detail ? ` · ${job.detail}` : '');
    const st = job.state || 'idle';
    const badge = document.getElementById('job-state');
    badge.textContent = st;
    badge.className = 'pill ' + (st === 'running' ? 'pill-running' : st === 'done' ? 'pill-ready' : 'pill-idle');
    const pct = Number(job.percent || 0);
    document.getElementById('job-bar').style.width = `${pct}%`;
    document.getElementById('job-pct').textContent = `${pct.toFixed(1)}% · Elapsed: ${fmtSec(job.elapsed_sec)}`;
    document.getElementById('job-eta').textContent = st === 'running' ? `Est. time left: ${fmtSec(job.eta_sec)}` : (st === 'done' ? 'Finished' : 'ETA: —');

    // Dynamically update website brand & tab title based on active video style/tool
    const toolStr = (job.tool || '').toLowerCase();
    let activeTitle = 'Mythology Animation Studio';
    if (st === 'running' || st === 'done') {
      if (toolStr.includes('stickman')) activeTitle = 'Stickman Dynamic Studio';
      else if (toolStr.includes('kinetic')) activeTitle = 'Kinetic Explainer Studio';
      else if (toolStr.includes('shadow')) activeTitle = 'Shadow-Puppet Studio';
    }
    document.getElementById('studio-brand').textContent = activeTitle;
    document.title = `Live Tasks — ${activeTitle}`;

    const tbody = document.getElementById('tools-body');
    tbody.innerHTML = (data.tools || []).map(t => {
      const cls = t.status === 'running' ? 'pill-running' : (t.status === 'ready' ? 'pill-ready' : 'pill-idle');
      return `<tr><td><strong>${t.name}</strong></td><td>${t.role}</td><td><span class="pill ${cls}">${t.status}</span></td><td class="mono">${t.task}</td></tr>`;
    }).join('');
  } catch (e) { console.error(e); }
}
refresh();
setInterval(refresh, 2000);
</script>
"""
    return _render_shell("Live Tasks", "tasks", body)


def render_glossary_page() -> str:
    body = """
<h1>Glossary</h1>
<p class="sub">Reusable character rigs, stage backdrops, sound effects, and voice presets saved in <code>memory/asset_registry.json</code>.</p>

<div class="card">
  <div class="card-title">Character Rigs (<span id="char-count">0</span>)</div>
  <div class="grid" id="char-grid"></div>
</div>

<div class="card">
  <div class="card-title">Stage Backdrops (<span id="stage-count">0</span>)</div>
  <table>
    <thead><tr><th>Stage ID</th><th>Builder</th><th>Description</th></tr></thead>
    <tbody id="stage-body"></tbody>
  </table>
</div>

<div class="card">
  <div class="card-title">Sound Effects &amp; Narrator</div>
  <table>
    <thead><tr><th>Cue</th><th>Generator</th><th>Details</th></tr></thead>
    <tbody id="sfx-body"></tbody>
  </table>
</div>

<script>
async function loadGlossary() {
  const res = await fetch('/api/glossary');
  const g = await res.json();
  const chars = Object.entries(g.characters || {});
  document.getElementById('char-count').textContent = chars.length;
  document.getElementById('char-grid').innerHTML = chars.map(([id, c]) => {
    const swatches = (c.palette || []).map(p => {
      const hex = (p.match(/#[0-9a-fA-F]{6}/) || ['#cccccc'])[0];
      return `<span class="swatch"><span class="dot" style="background:${hex}"></span>${p}</span>`;
    }).join('');
    const voice = c.voice ? `${c.voice.name || ''} (${c.voice.gender || ''})` : 'non-speaking';
    return `<div class="item-card">
      <div class="item-head"><span class="item-name">${id}</span><span class="mono">${c.function || ''}</span></div>
      <div class="mono">Voice: ${voice}</div>
      <div class="swatch-row">${swatches}</div>
      <ul class="clean">
        <li>Props: ${(c.props || []).join(', ')}</li>
        <li>Used in: ${(c.used_in || []).join(', ')}</li>
      </ul>
    </div>`;
  }).join('');

  const stages = Object.entries(g.stages || {});
  document.getElementById('stage-count').textContent = stages.length;
  document.getElementById('stage-body').innerHTML = stages.map(([id, s]) =>
    `<tr><td><strong>${id}</strong></td><td class="mono">${s.builder || ''}</td><td>${s.description || ''}</td></tr>`
  ).join('');

  const sfx = Object.entries(g.sfx || {});
  document.getElementById('sfx-body').innerHTML = sfx.map(([id, s]) =>
    `<tr><td><strong>${id}</strong></td><td class="mono">${s.function || (s.functions || []).join(', ')}</td><td>${s.description || 'Procedural 48 kHz WAV'}</td></tr>`
  ).join('');
}
loadGlossary();
</script>
"""
    return _render_shell("Glossary", "glossary", body)


def render_stories_page() -> str:
    body = """
<h1>Stories &amp; Episodes</h1>
<p class="sub">All stories worked on in <code>projects/</code>, including scene counts, provenance notes, and rendered MP4s.</p>

<div id="stories-list" class="grid"></div>

<script>
async function loadStories() {
  const res = await fetch('/api/stories');
  const data = await res.json();
  const list = document.getElementById('stories-list');
  if (!data.stories || !data.stories.length) {
    list.innerHTML = '<div class="card">No stories found in projects/ yet.</div>';
    return;
  }
  list.innerHTML = data.stories.map(s => {
    const cls = s.status === 'rendered' ? 'pill-rendered' : 'pill-draft';
    const partLabel = s.part ? `Part ${s.part}${s.total_parts ? '/' + s.total_parts : ''}` : '';
    const outs = (s.outputs || []).map(o => `<li><span class="mono">${o.filename}</span> — ${o.size_mb} MB</li>`).join('');
    return `<div class="item-card">
      <div class="item-head">
        <span class="item-name">${s.title}</span>
        <span class="pill ${cls}">${s.status}</span>
      </div>
      <div class="mono">${s.episode_id}${partLabel ? ' · ' + partLabel : ''} · ${s.scene_count} scenes</div>
      ${s.style ? `<div class="mono" style="margin-top:4px;">Style: ${s.style}</div>` : ''}
      ${s.source_note ? `<p style="font-size:13px;color:var(--muted);margin:10px 0 0;">${s.source_note}</p>` : ''}
      ${outs ? `<ul class="clean">${outs}</ul>` : '<p class="mono" style="margin-top:10px;">No rendered MP4 yet</p>'}
    </div>`;
  }).join('');
}
loadStories();
</script>
"""
    return _render_shell("Stories", "stories", body)


class StudioDashboardHandler(BaseHTTPRequestHandler):
    def __init__(self, *args: Any, cfg: StudioConfig, **kwargs: Any) -> None:
        self.cfg = cfg
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args: Any) -> None:
        return  # Keep terminal output quiet

    def _send(self, content: str | bytes, content_type: str, status: int = HTTPStatus.OK) -> None:
        raw = content.encode("utf-8") if isinstance(content, str) else content
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        path = urlparse(self.path).path.rstrip("/") or "/"
        if path in ("/", "/tasks"):
            self._send(render_tasks_page(), "text/html")
        elif path == "/glossary":
            self._send(render_glossary_page(), "text/html")
        elif path == "/stories":
            self._send(render_stories_page(), "text/html")
        elif path == "/api/status":
            payload = {
                "active_job": read_active_job(self.cfg),
                "tools": detect_running_tools(self.cfg),
            }
            self._send(json.dumps(payload), "application/json")
        elif path == "/api/glossary":
            self._send(json.dumps(load_glossary(self.cfg)), "application/json")
        elif path == "/api/stories":
            self._send(json.dumps({"stories": scan_stories(self.cfg)}), "application/json")
        else:
            self._send("Not Found", "text/plain", status=HTTPStatus.NOT_FOUND)


def create_server(host: str = "127.0.0.1", port: int = 8765, cfg: StudioConfig | None = None) -> ThreadingHTTPServer:
    resolved_cfg = cfg or load_config()
    handler = partial(StudioDashboardHandler, cfg=resolved_cfg)
    return ThreadingHTTPServer((host, port), handler)


def serve_dashboard(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = create_server(host=host, port=port)
    print(f"Studio dashboard running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
