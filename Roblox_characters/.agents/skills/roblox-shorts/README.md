# Roblox Shorts story engine

The shared engine and skill instructions used to create vertical stories in a blocky game world. The reusable template contains the Three.js scene engine, story planner, character and motion systems, captions, voice tools, renderer, bundled runtime assets, and regression tests.

## What this repository contains

- `SKILL.md` and the accompanying guides describe the story workflow and saved production preferences.
- `AGENTS.md` connects the installed Dravo production handoff, casting sheets, visual references, and existing engine guides.
- `template/` contains the reusable engine, setup tools, example stories, scenes, and custom components.
- `template/lib/` contains the shared rendering, character, camera, lighting, material, and animation code.
- `template/tests/` contains the existing maintenance and regression checks.
- `reusable/` preserves components and maintenance tools from completed productions, with prerequisites and reuse limits documented for each bundle.
- `trend-analysis.md` and `template/trends.mjs` provide Roblox-only trend research, optional YouTube discovery, and local evidence reports for YouTube, TikTok, and Instagram videos.
- Bundled fonts, textures, faces, models, music, sound effects, and their existing source/license records remain with the engine.

Finished videos, paid narration, project render folders, installed packages, downloaded browser binaries, credentials, and source archives are excluded from Git. The separate ForgeGUI clipping workflow and individual video-production folders are outside this repository.

## Production handoff

Start with [AGENTS.md](AGENTS.md), [current story and quality direction](production-handoff/CURRENT-DIRECTION.md), and [production-handoff/README.md](production-handoff/README.md). The supplied Dravo V1 pack is installed under `production-handoff/dravo-v1/`, with five original instruction documents and 18 reference images. The user's 2026-12-08 direction opens story choices and sets three new animation/editing references; older story formulas and modes are optional. Follow the handoff alongside `SKILL.md` and `template/DIRECTING.md`, retaining slower future narration, motion fixes, continuity, and existing asset-download limits.

The images guide casting and art direction. They do not automatically supply matching rigged characters or 3D models. New handoff-based stories use the engine's existing directed mode so voiceover and on-screen dialogue can be staged separately.

## Run the engine

Use a separate working copy for production so the shared example and engine remain reusable. With Node.js and npm available, run the existing setup from the template directory:

```powershell
cd template
node setup.mjs
```

Follow `AGENTS.md` and `SKILL.md` to choose a story, approve narration, plan the scenes, inspect stills, and render. Setup installs the dependencies and performs its own readiness check; it does not supply API credentials.

For a paid voice provider, copy `.env.example` to `.env` inside the working template and fill in the keys locally. Keep `.env` out of Git. Saved or generated narration belongs in the ignored `voice/` directory.

## Roblox trend research

Ask the skill to **"analyze recent Roblox story video trends"** or **"give me Roblox short ideas based on current trends."** It researches public sources, compares dated evidence, and proposes original adaptations while keeping the existing story preferences and approval steps. See [the trend analyzer guide](trend-analysis.md) for source requirements, limitations, and commands.

The analyzer runs with Node.js alone; rendering dependencies and voice keys are unnecessary. From `template/`, `node trends.mjs --help` lists commands. `node trends.mjs analyze evidence.json` creates Markdown and JSON reports from collected evidence. Optional `node trends.mjs youtube` discovers recent YouTube candidates using a local `YOUTUBE_API_KEY`. Without that key, the skill can collect accessible public evidence through search/browser tools and use the import command. TikTok and Instagram use this import route; they do not have automatic API discovery here.

Reports describe the sampled videos, not a platform-wide trend ranking. Missing metrics remain unknown; metadata cannot establish actual animation or audio quality, and a short runtime does not establish vertical format. Generated reports in `trends/` are local and ignored by Git.

## Existing checks

From `template/`, after dependencies are available:

```powershell
node --test --test-concurrency=1 tests/*.test.mjs
```

These tests do not replace the normal story, frame, visual, motion, or final-audio review described in the skill.

The focused review workflow and the user's two-hour production target are in [production-speed.md](production-speed.md). The shared renderer saves phase timings in `out/performance-last.json` and a bounded `out/performance.jsonl` history. Reusable still previews and selected-line review avoid repeatedly drawing an unchanged storyboard; all physical/readability checks remain active.

## Optional Kenney library

The local installation uses `template/kits/kenney` as a directory junction to a separate approved asset library. That machine-specific junction and the external library are not uploaded. Keep the existing engine integrations and index entries; restore the approved library and recreate the junction before using those models in another checkout. See `kenney-assets.md` for pack names, layout, normalization, palette controls, and existing license records.

## Preserved production work

See [the reusable source library](reusable/README.md) for the stone stage/cart and contact choreography, Three Blinks red lighting, starry sky, animated portal and creature, offline planner guards, and audio-remux techniques. These source bundles require deliberate adaptation into a configured production project; their documentation identifies external inputs and unfinished tools.

Existing finished videos and retained projects stay in their original folders. `drawing-town-reuse.md` records additional project components that have not been migrated into this template; it is a preservation record, not a claim that those project files are included here.

Keep third-party asset and font license/source files with the material they describe. This repository does not replace those individual terms with a new blanket license.
