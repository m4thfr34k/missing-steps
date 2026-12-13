# Repro log

A clean-machine re-run of [COMMANDS.md](COMMANDS.md), done after the write-up, from the commands as written. "Clean" means a new user account, container, or VM that did not already have this project's dependencies, caches, or chat history.

The original session verified the scene headlessly on the machine in [VERSIONS.md](VERSIONS.md). That machine already had Blender, the skills checkout, and the Codex session. It is logged here so the headless evidence stays next to the definition of pass. It is not a clean-machine pass.

## What "pass" means for this build

COMMANDS.md step 1 exits 0 and prints a line beginning with `@@JSON@@` that includes `"ok": true`, `"objects": 367`, and `"cherries": 14`.

COMMANDS.md step 2 opens the Blender GUI on the camera. The timeline runs from frame 1 to frame 240 at 24 fps. Markers: Sketch 1, Massing 49, Detail 89, Built 133, Dusk 191.

The pictures to compare are [`media/Dusk.png`](media/Dusk.png) and [`media/final_timeline.mp4`](media/final_timeline.mp4). Render time can differ from 2.955 s/still and 1.136 s/frame. The object count and the cherry count do not depend on the GPU.

## Runs

| Date | Who | Machine | Result | Notes |
|---|---|---|---|---|
| 2026-12-12 | original session | Ubuntu 24.04.5 LTS, the build machine, not clean | headless check passed; clean-machine pass not run | Interactive playback was not watched |

## Log

### 2026-12-12 — original session

- Result: headless verification passed on the build machine. A clean-machine pass has not been run.
- Started from: the Codex Desktop session that wrote the script. The skills checkout and Blender 5.3.1 were already installed.
- Followed COMMANDS.md through step: COMMANDS.md was written from that session. The session's own rebuild was `run_in_blender.py --empty build_castle.py`, which COMMANDS.md step 1 replaces with `blender -b --python`.
- Versions differed from VERSIONS.md: this is the machine VERSIONS.md records.
- Stuck at: finished the headless gate. GUI scrubbing is still open.
- Notes: `transcripts/verification/reopen.json` reports Blender 5.3.1, frame range 1–240, 24 fps, markers Sketch 1, Massing 49, Detail 89, Built 133, Dusk 191, 367 objects (134 mesh, 209 curve, 23 light, 1 camera), 14 trees. `build.json` reports `"ok": true`, 367 objects, 14 cherries, OptiX, RTX 3080 Ti. `framing.json` reports pass, 240 samples, 0 failures. `qa_extended.json` reports pass, 0 errors. `scene_audit.json` reports no issues. The Pass 4 judge approved the stills and the QA JSON. Scene audit counted 156 objects; the reopen count is 367. Both numbers are in those files.
