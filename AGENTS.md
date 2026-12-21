# GenAnimation — Root Agent Instructions

## Mandatory Live Retro Pipeline Monitor (ALWAYS DO THIS)
Whenever a user asks to generate, render, or preview **any** video in this repository (`2.5d`, `2d`, or `roblox`), you MUST:

1. **Start and open the local retro CRT monitor** (if `http://127.0.0.1:8787` is not already listening):
   ```powershell
   Start-Process -FilePath ".\.venv\Scripts\python.exe" -ArgumentList "shared\monitor\server.py --port 8787 --open" -WindowStyle Hidden
   ```
   *(If calling a command via `run.ps1`, `run.ps1` automatically ensures the server is running and opens the browser.)*
2. **Keep the live status updated in real time** via `shared/monitor/active_job.json`:
   - `run.ps1`, `2.5D(stickman)/src/studio/adapters/styles/remotion_style.py`, `2D_characters/src/studio/adapters/animation/shadow_puppet.py`, `Roblox_characters/engine/chatterbox_voice.py`, and `Roblox_characters/engine/render.mjs` automatically report their active functional node(s) and percentage to `shared/monitor/active_job.json`.
   - For any custom/manual step (e.g., authoring a script or running FFmpeg verification), update progress with:
     ```powershell
     .\.venv\Scripts\python.exe shared\monitor\status.py --flow <p25d|p2d|roblox> --state running --tool "<Tool Function>" --task "<Current Step>" --percent <0-100> --active "<node_ids>" --done "<done_node_ids>"
     ```
3. **Never skip the monitor** when generating videos — and when finished, mark `--state done --percent 100` (or `--state error` on failure).

## Mandatory Roblox 3D Continuity & Narration-Sync Gate
Because `"directed": true` only animates what is explicitly written in `engine/story.json`, never treat `DIRECTOR'S NOTES` or `out/problems.txt` as optional:

1. **Write narration strictly around visible actions and real props** (use `make` or `custom/<name>.js` for hero props rather than narrating actions off-screen).
2. **Enforce strict planning** (`.\run.ps1 -Pipeline roblox -Step plan` / `-Step prep` now run `node plan-scene.mjs story --force --strict` by default; pass `-AllowNotes` only for rough drafts).
3. **Check `engine/ledger.txt`** after planning to verify character positions, poses, facing, and held prop ownership carry cleanly across consecutive beats.
4. **Use beat-level `cues` + continuous `act`** for physical actions or impacts that span camera cuts so timing stays locked to the exact spoken word.
5. **Inspect `engine/stills/sheet.jpg` and clear `engine/out/problems.txt`:** `.\run.ps1 -Pipeline roblox -Step video` fails on any remaining `READ`/`FRAME`/`CLIP` line in `out/problems.txt` (unless `-AllowNotes` is passed). Fix flagged beats in `story.json` and re-check with `node render.mjs line <n>` before finishing.
