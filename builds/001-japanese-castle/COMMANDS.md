# Commands

The path that works from this repository is two Blender commands. The original session also called `run_in_blender.py` from a local blender-core skill checkout. That runner is not in this repository. The script itself loads factory settings when Blender is started with `-b`, and it saves `castle.blend` next to `build_castle.py`.

Do not commit `castle.blend` or `castle.blend1`. A saved blend embeds the directory it was written from.

## 0. Starting point

- Clean machine: Blender 5.3.1 on `PATH` as `blender`, or at `/usr/local/bin/blender`. The Codex session, the skills checkout, and a prebuilt blend are not required for the rebuild.
- Working directory: the repository root, after a clone. The script keys off its own path, so the current directory does not have to be `src/`.
- What "done" looks like: the headless command exits 0 and prints a line that starts with `@@JSON@@` and includes `"ok": true`, `"objects": 367`, and `"cherries": 14`. The GUI command opens the camera view on a 240-frame, 24 fps timeline with markers Sketch, Massing, Detail, Built, and Dusk.

## 1. Rebuild the scene, headless

```bash
# One command. Writes builds/001-japanese-castle/src/castle.blend
/usr/local/bin/blender -b --python builds/001-japanese-castle/src/build_castle.py
```

Expected: exit code 0. The last printed record looks like the published `transcripts/verification/build.json`: `"ok": true`, device, `"objects": 367`, `"cherries": 14`. On the published run the device was `OPTIX` and `NVIDIA GeForce RTX 3080 Ti`. Another GPU, or CPU, still builds the scene. The device field then names whatever Cycles selected.

The script sets Blender's save-version preference to 0 for this save, so the command does not write `castle.blend1`.

Seeds fixed in `src/build_castle.py`: `random.seed(1527)`, `random.Random(29878)`, `random.Random(5179)`, `random.Random(3377)`, `random.Random(542)`.

## 2. Open the GUI and scrub

Launch Blender with the script so the session is fresh. The script raises `RuntimeError` if a file is already open or the session is dirty.

```bash
# Builds the scene, saves src/castle.blend, and leaves the GUI on the camera
/usr/local/bin/blender --python builds/001-japanese-castle/src/build_castle.py
```

Expected: the viewport is the camera, overlays are off, and shading is Material. Press Shift+Left Arrow to return to frame 1, then Space to play.

| Marker | Frame |
|---|---:|
| Sketch | 1 |
| Massing | 49 |
| Detail | 89 |
| Built | 133 |
| Dusk | 191 |

The frame range is 1–240 at 24 fps (10 seconds). This is the command the session reported for scrubbing the timeline. Interactive playback was not watched during the original headless run. See [REPRO-LOG.md](REPRO-LOG.md).

## 3. Commands the original session actually ran

These need `~/.agents/skills/blender-core/scripts/run_in_blender.py` from EL4CTEO/blender-skills. They are the verification gate in prompt 1. The audit records `--which` once, `--list` once, `env_report` twice, `--empty` builds five times, `scene_audit` once, `qa_check` three times, `camera_frame` once, and `render_batch` twice.

```bash
python3 ~/.agents/skills/blender-core/scripts/run_in_blender.py --which
python3 ~/.agents/skills/blender-core/scripts/run_in_blender.py --list
python3 ~/.agents/skills/blender-core/scripts/run_in_blender.py --tool env_report
python3 ~/.agents/skills/blender-core/scripts/run_in_blender.py --empty build_castle.py
```

The `--empty` rebuild is the gate that produced `transcripts/verification/build.json` on the original machine (exit 0, 367 objects, 14 cherries). Step 1 is the same rebuild without that runner.

Final stills and `final_timeline.mp4` were rendered with Cycles on OptiX at 1920×1080. The published copies are already in `media/`. Rendering them again needs a Cycles device and the render steps from prompt 1. Those pass folders (`renders/pass-01/` through `renders/pass-04/`) were kept in the original project and are not in this repository. The review shots that were kept are `media/pass-01-review.png` and `media/pass-04-review.png`.
