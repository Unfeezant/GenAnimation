# Production time and focused review

User preference, 2026-12-10: aim for about two hours of active production for an ordinary 45–60 second short. The previous production spent hours building and correcting custom staging before the final export. Reduce that work and repeated previews; lowering export resolution alone does not solve it.

This is a planning allowance, not a measured guarantee or a promise of a perfect first check. A new rig, complicated rescue/transfer, many unique sets, provider outage, or a substantially longer film can exceed it. Explain an actual scope issue early. Approval waiting time is separate from active work. Preserve approved scripts, casting, voice, look, and meaningful physical actions.

## Spend the time on decisions that prevent revisions

- Use existing local character designs, reusable sets, camera patterns, and verified motion/grip components where they fit the brief. Do not invent a new all-purpose scene system for every video. New stories and variations remain welcome.
- Before coding the whole story, identify its hardest visible interaction, the dialogue boundaries, and the camera that must show the contact or reveal. Test that interaction early, including a quiet narration interval and any necessary character speech. Still mouths during voiceover; lip-sync the actual visible speaker only.
- Settle script, cast, narration, and word timing before building out shots. Reuse paid audio and aligned timings unless speech actually changes. A camera adjustment is not a reason to regenerate audio.
- Collect actual failures and fix them together. After a change, review the affected lines and contact moments. Finish with one complete storyboard review; repeated complete sheets after each small adjustment add little information.
- Use normal final lighting and materials in small previews. Existing 540-wide stills are suitable for framing. Extra low-resolution, low-frame-rate whole-video exports are optional reviews, not another mandatory stage. Keep the final 1080 × 1920, 30 fps settings unless the user requests a change.
- Keep collision, seating, framing, contact, and readability checks enabled. Cached images are review aids, not a certificate of motion or final mix quality. Inspect encoded motion and listen to an appropriate mixed sample, recording unavailable review honestly.
- Parallelize independent planning, research, and geometry/code audits when useful. Run only one renderer at a time and keep the existing single drawing-page default; multiple drawing pages remain experimental.

## Provisional allowance for an ordinary short

| Work | Minutes |
| --- | ---: |
| Script, cast, shot plan | 15 |
| Speech and word timing | 10 |
| Staging and hardest-interaction test | 35 |
| Storyboard review and focused corrections | 25 |
| Final export | 20 |
| Encoded picture/audio verification and delivery | 10 |
| Remaining contingency | 5 |

At roughly 45 minutes, check whether the core interaction works and whether the remaining plan fits the allowance. At roughly 90 minutes, report any concrete risk of exceeding two hours. Repeated exploratory audits without a new failure are not part of the default workflow. Finish required verification; do not substitute a deadline for quality or promise an untested speedup.

## Renderer support

The shared renderer records stage wall times and preview/render counts in `out/performance-last.json` and a bounded history, `out/performance.jsonl`. Use these with production notes for time spent on voice, authoring, and corrections; render receipts cannot measure time spent editing between commands.

For still review, use the renderer's reusable preview cache and selected-line review instead of deleting and rebuilding a full sheet. Source, timing, quality, or asset changes must invalidate affected previews. Outdated or missing previews must be labeled pending and excluded from the current sheet. `--fresh` is for an intentional redraw, not routine review.

New productions must copy the current shared renderer and its helper modules. Existing accepted videos and retained working copies are not silently updated. Never recreate a deleted production just to benchmark this change.

## Installed shortcuts (2026-12-10)

- Repeating the same `node render.mjs stills` command now reopens a verified current sheet without starting Chromium. It checks source/asset contents, effective options, manifest, image hashes and review artifacts first. Changed, missing, corrupt or uncertain inputs fall back to normal drawing and checks. `--fresh` deliberately redraws. Keep cached findings visible; a cache hit does not approve a scene.
- New stills run an advisory geometric visibility check. Use `node render.mjs visibility 13.2,14.1,15.0 --subjects reed,finn` to check important views early, or `visibility --lines 2,5-7`. Reports identify subjects and opaque blockers in `out/visibility-last.json`; they never move the camera or excuse a blocked action. Custom rigs and prop inserts may need explicit sample points through `lib/visibility-check.js`. These sampled checks supplement actual pictures and encoded motion.
- The base soundtrack and event-dependent SFX mix have separate, bounded content-verified caches. Camera-only edits reuse unchanged sound. Actual narration bytes, speech timing, sound controls, sound files, mixer code and FFmpeg capabilities invalidate the appropriate stage. Required audio failures stop export rather than silently dropping music or effects.
- For an audio-only correction after a current export, use `node render.mjs remux --in out/video.mp4 --out out/video-audio.mp4`. Change only documented top-level `music`, `musicVolume`, `sound` or `sfx` controls. This needs the video’s adjacent `.picture.json` receipt. It refuses changed narration, timing, beat data, scene code or assets; records actual local files loaded by the scene (including generated cue files); and checks that the source stayed unchanged during rendering. It verifies the source, stream-copies the picture, and verifies identical video packets, timestamps and stream metadata plus full picture/audio decoding. It writes a new output, leaving the previous export available for comparison. Listen to the revised mix before delivery. Older videos without a receipt need a normal export first; do not regenerate an accepted video just to obtain one.
- Install a selected preserved source component with `node reusable/install.mjs inspect <bundle> custom/<file.js> --to <project>` followed by `install` with the same arguments. The helper copies local imports, checks runtime prerequisites, refuses conflicting project files and avoids archived runtimes. Read the bundle guide and recalibrate cast, scale, timing and contact for the new story; installation is not motion approval.

The renderer’s final resolution, frame rate, materials, shadows, effects and encoder settings remain the production settings. Keep one renderer and one drawing page. The new helpers (`review-session.mjs`, `picture-reuse.mjs`, `lib/visibility-check.js`, and `audio/audio-cache.mjs`) must accompany the renderer in new workspaces.

Each reusable encoded picture piece now keeps its original loaded-resource hashes plus picture and SFX-event hashes. Changed generated cue data invalidates the original piece, and old pieces without this metadata are redrawn once. Completed verified pieces still resume after interruption; a previous picture cannot be certified using resources loaded by a later browser. The full-frame check record keeps its own resource inventory, so an interrupted render cannot attach another run's resources to its correction state. Pure generated director plans retain the existing shared/per-line fingerprints, avoiding a full redraw after an unrelated shot edit.

Resumed verification found and corrected three revision-cache gaps. Still reviews now retain the original loaded-resource inventory, including generated cues outside the normal source trees, and validate it in both the browser-free and normal selected-line paths. Older receipts need one redraw; externally loaded or changing inputs cannot certify reuse. Later lines also depend on door commands inherited from earlier lines at the same place. Piece cuts follow the first emitted frame belonging to the new line, and their dependencies cover the actual emitted timestamps, avoiding a stale frame at a fractional-second boundary. Keep the usual visual and motion review after revisions.

## Keep model work moving

The previous resumed production had 22 failed provider turns before final export, including rate limits, dropped streams and upstream timeouts. The installed global `user.provider-recovery` plugin applies bounded backoff to these known transient failures for `xingchi` and `xingchiapi`, without switching model, lowering reasoning effort or removing images. It does not solve an upstream outage. Avoid a burst of speculative audits on that same provider; use one independent audit at a time when rate limits are recurring, and batch local reads and related corrections. Keep unrelated files assigned to separate agents.

Read the current target block before editing it. After a patch mismatch, inspect the exact current code and correct the patch rather than repeatedly submitting the same stale text. Record one concise project status with script/voice hashes, current failures, changed lines and next action so resumed sessions can continue without reconstructing the project.

## Verification limits

An isolated local fixture measured an unchanged two-still review at 21.0 seconds on its first run and 1.1 seconds on repeat, with no browser on repeat. A one-second renderer export retained 1080 × 1920 at 30 fps; its audio-only revision drew zero frames. These are maintenance checks, not a full-short benchmark or a prediction of time saved on every video. Measure the next real production with the existing phase receipts and authoring notes.

A subsequent 8.23-second legacy scene test used four characters, an interior and exterior, local furniture/props and unchanged recorded narration at 1080 × 1920, 30 fps. First export took 658.375 seconds; unchanged export took 141.725 seconds with all 247 planned frames reused; a line-3 face edit took 214.627 seconds with 31 frames redrawn and 216 reused. The five unaffected revised pieces were byte-identical; decoded changes stayed within the intended 31 frames. Soundtrack, final mix and SFX plan hashes matched in every run, and all exports decoded cleanly. This fixture retained known legacy collision/stability and expression-readability issues, so it is evidence for cache behavior and revision timing, not a new visual-quality approval. Scene creation still cost 78–90 seconds per export. Results: `../work/reuse-scene-test-results-20261210/index.html`; state/evidence details: `../references/reuse-scene-test-checkpoint.md`. Full story-authoring time and the two-hour production goal remain unmeasured.
