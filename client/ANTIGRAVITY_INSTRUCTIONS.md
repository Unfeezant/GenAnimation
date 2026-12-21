# GenAnimation — Instructions for User's Antigravity

Use this guide to set up local GPU rendering tools once and generate videos from the private GenAnimation website without keeping intermediate files on the user's PC.

## 1. One-Time Setup

Run once with the server URL and API key provided to the user:

```powershell
.\setup.ps1 -ServerUrl "https://YOUR-WEBSITE-URL" -ApiKey "USER_API_KEY"
```

If any tool is reported `MISSING`, install it:
- **Python 3.12**: `winget install Python.Python.3.12`
- **FFmpeg & FFprobe**: `winget install Gyan.FFmpeg`
- **Node.js LTS**: `winget install OpenJS.NodeJS.LTS`

Verify:

```powershell
python runner.py check
```

## 2. Generate a Video (Ephemeral Intermediates)

Whenever the user asks to generate a `2.5d`, `2d`, or `roblox` video:

```powershell
python runner.py render-job `
  --pipeline 2.5d `
  --title "Video Title" `
  --script "Full narration or scene script" `
  --output-dir ".\output" `
  --render-cmd '<local-renderer> --input "{work_dir}" --output "{output}"'
```

What happens automatically:
1. Sends the request to the private server (`POST /api/jobs`).
2. Downloads the signed, single-job intermediate bundle into a temporary directory (`%TEMP%\genanim-job-<id>\`).
3. Renders on the **user's GPU**.
4. Saves **only the final `.mp4`** into `--output-dir`.
5. **Deletes all intermediate files** from `%TEMP%\genanim-job-<id>\` in a `finally` block (even if the render fails) and notifies the server (`POST /api/jobs/{job_id}/complete`).
