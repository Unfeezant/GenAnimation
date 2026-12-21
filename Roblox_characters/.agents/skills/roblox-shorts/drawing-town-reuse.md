# Retained Drawing Town source

Storage cleanup, updated 2026-12-10: the user requested removal of past-project story files while preserving the engine, character/story continuity, and everything in `../story-work/`. `../drawing-town/` contains unique code and art, so it is not an expendable copy of the template. Reusable source remains; the obsolete generated scene, storyboard/ledger, duplicate draft, per-line clips/stills/diagnostics and per-take voice cache were removed. See `../CLEANUP-past-story-files-2026-12-10.json` for the exact deletion list and verification.

## Reusable material to preserve

- `custom/` contains 27 files: the paper-town variants, pencil/eraser props, drawing effects, trap/pit/boundary effects, homework room and notebook. Preserve `custom/shared/` with the components; helpers import other project helpers and the project's model loader.
- `character-detail.mjs`, `story-diversity.mjs`, `lib/blocky/camera-intel.js` and `lib/blocky/detail.js` are examples of project additions absent from the current shared template. Several project engine files differ from the template and reference these additions. Do not replace or delete them based only on a matching VERSION.
- `faces/` includes 12 Face2 PNGs absent from the template. Preserve these along with any related face metadata before considering deduplication.
- Approved character looks and their supplied-sheet mapping are preserved in `../references/characters/drawing-town-looks.json` and `drawing-town-character-mapping.md`.
- Final narration, original complete Fish narration, and both sets of timing/lip-sync data remain in `../drawing-town/voice/`. Per-take caches were removed after preserving both complete recordings. Preserve these masters to avoid regeneration costs.
- `../drawing-town/production-record.json` preserves the generated scene's resolved `faceSeed: 561209` and caption `y: 0.68`. The approved words and full cast/settings remain in `approved-script.txt` and `story.json`.

These components are retained for deliberate reuse; retention does not mean they have been migrated into or tested as part of the shared template. For future use, inspect their imports and project assumptions, extract a bounded reusable component, and verify it in an isolated preview. Do not blindly copy the older project engine over the improved template.

## Existing dependencies and evidence

`../motion-work/prepare-motion-preview.mjs` reads `../drawing-town/story.json` for the supplied cast. Both the preparation and motion verification use `out/drawing-town.mp4`. The completed reference comparison also links selected decoded Drawing Town frames under `out/encoded-review/drawing-town/` and `out/encoded-review/group-framing/`; both complete evidence folders remain. Keep these dependency files, `out/review.html` and the compact final audits. The old motion-review page, three per-line clips, per-line decoded frames and `stills/sheet.jpg` were removed in the 2026-12-10 cleanup.

The current Part 2 `voice-runner.mjs` still reads `../drawing-town/.env` relative to the workspace root. Preserve that credential file without displaying it. Everything under `../story-work/`, including older archives and the current corrected video, was excluded from cleanup and verified unchanged.

The existing `kenney-preview/node_modules` junction points through `drawing-town/node_modules` to the missing historical `fourth-footstep/node_modules`. This was already broken before this cleanup. Neither junction was removed or changed as part of storage cleanup. The motion preview instead uses the retained cached packages under `../motion-work/dependencies/`.

Before any later removal of the retained project source, migrate the reusable additions and art, update the cast/reference dependencies, and handle directory junctions explicitly. Credentials, shared asset-library files, engine improvements and the accepted export must remain protected.
