# What went wrong

The published script is Pass 4. Passes 1–4 are autonomous iterations of the builder/judge gauntlet inside prompt 1. Daniel sent that one build prompt. The orchestrator, the builder subagents, and the independent judge subagents then ran every pass on their own until the checks passed and the Pass 4 judge approved the build. No person tested a pass, spotted an error, and sent a follow-up prompt. Passes 1–3 were kept. This file is the QA progression from `transcripts/METRICS.json` and the judge notes in `transcripts/BUILD_LOG.md`.

The audit also stores a second user message, "Work outside of the sandbox as needed", in [PROMPTS.md](PROMPTS.md). It was recorded after the four builder subagents had already started. It did not review a pass or start the next one.

Standard `qa_check` reported 0 errors on every pass and still set `pass` to false, because the scene is 473,668 triangles and that checker skips z-fighting and floating above 300,000 triangles. The extended check used a 750,000-triangle limit. That is the series below.

| Pass | Scene-audit issues | Extended QA errors | Standard QA |
|---|---:|---:|---|
| 1 | 23 | not recorded | 0 errors, 187 warnings, z-fighting and floating skipped, pass false |
| 2 | 0 | 18 | 0 errors, 135 warnings, same two checks skipped, pass false |
| 3 | 0 | 1 | 0 errors, 135 warnings, same two checks skipped, pass false |
| 4 | 0 | 0 (pass true, 152 warnings, nothing skipped) | 0 errors, 135 warnings, same two checks skipped, pass false |

## 1. Pass 1 scene audit reported 23 issues

- Symptom: `unapplied_scale` 3, `duplicate_suffix` 19, `origin_far` 1. Eleven preview PNGs. The Pass 1 judge said the requested elements were visible, the foreground needed more room, and the white stages needed stronger contrast. Extended QA was not recorded for this pass.
- Why it failed: those 23 audit issues, plus the framing and contrast notes from the judge.
- Fix: Pass 2's scene audit reported 0 issues. The builders revised the framing again before Pass 4, still inside the same gauntlet. The Pass 1 and Pass 4 review shots are `media/pass-01-review.png` and `media/pass-04-review.png`.
- Where it shows up: `transcripts/METRICS.json` `scene.pass_progression`, `transcripts/BUILD_LOG.md` agent 5, prompt 1 in [PROMPTS.md](PROMPTS.md).

## 2. Pass 2 extended QA reported 18 errors

- Symptom: extended QA `pass` false, 18 errors, 146 warnings, nothing skipped. The Pass 2 judge reported 12 detached reed parts and six overlap groups affecting tiles, lattice, reeds, a blossom, and a pine. Tool output quoted in the build log names z-fighting on `Tenshu | 1 • lattice` (260 overlapping coplanar triangle pairs) and `Tenshu | 2 • kawara` (8 pairs). The same judge said the foreground path ended before the frame.
- Why it failed: overlapping and detached geometry, recorded by extended QA, and a path that stopped inside the frame.
- Fix: Pass 3 reduced extended QA to 1 error. The path was extended past the frame by Pass 4. The Pass 4 judge said the path continues beyond the frame.
- Where it shows up: `transcripts/BUILD_LOG.md` pass table, agent 4, agent 5, and agent 6.

## 3. Pass 3 left one reed-bed overlap

- Symptom: extended QA `pass` false, 1 error, 152 warnings. The logged evidence is `z-fighting: Moat • reed beds (1 overlapping coplanar tri pairs)`. The Pass 3 judge visually approved the castle, grounds, stages, dusk, and petals, and named that reed-bed pair as the remaining QA blocker. Scene audit was clean.
- Why it failed: one coplanar triangle pair in `Moat • reed beds`.
- Fix: Pass 4. The builder report says the reed stems and heads were given 4 cm of overlap on the way through Pass 3, and Pass 4 cleared the remaining pair. Pass 4 extended QA: `pass` true, 0 errors, 0 skipped checks, 152 warnings.
- Where it shows up: `transcripts/BUILD_LOG.md` agent 4 and agent 5. Final reports: `transcripts/verification/qa_extended.json` and `qa_check.json`.

## 4. Pass 4 still carries warnings, and standard QA still skips two checks

- Symptom: extended QA passed with 152 warnings, 17 back-to-back pairs, and 2 enclosed parts (`Blossoms 09`, `Blossoms 10`). Most warnings are `no UV map`. Standard `qa_check` on the same file is `pass` false with 0 errors because z-fighting and floating were skipped: `473668 tris > max_tris 300000`.
- Why it failed: the warning list is the checker doing what it was set to do on a procedural scene with no image textures, above the standard triangle cap. The independent judge approved Pass 4 after reading the PNGs and the JSON, including this skip.
- Fix: the extended check, with the 750,000-triangle limit, is the geometry gate that passed. Both JSON files are in `transcripts/verification/`.
- Where it shows up: `transcripts/verification/qa_check.json`, `transcripts/verification/qa_extended.json`, the QA note in `transcripts/BUILD_LOG.md`.

## 5. Several commands ran before the file they read existed

- Symptom: the audit's missing-file hits include `/tmp/base.py`, `renders/pass-04/` before that directory existed, `renders/verification/reopen.json` before it was written, and `/tmp/castle.blend`.
- Why it failed: those commands ran earlier in the gauntlet than the file they named. A `cpu.max` cgroup read failed while skill files were being concatenated. One row matched the text `Build passes` and its evidence is an exit-0 build.
- Fix: the final verification files are in `transcripts/verification/`. `reopen.json` reports Blender 5.3.1, frames 1–240, 24 fps, 367 objects, and 14 trees. The published script does not read `/tmp/base.py`.
- Where it shows up: `transcripts/BUILD_LOG.md`, section "Failures, errors and fixes".

## 6. A media check printed a traceback, and the exception text was not kept

- Symptom: at 2026-12-13T01:31:24Z the audit records a Python traceback from `uv run --no-project --with av --with pillow python /tmp/media_check.py`. The stored evidence is only `Traceback (most recent call last):`.
- Why it failed: the exception type and message were not kept.
- Fix: the later media record says the movie decoded to 240 frames. `transcripts/verification/media.json` reports h264, `yuv420p`, 1920×1080, 24 fps. `media/final_timeline.mp4` is that file.
- Where it shows up: `transcripts/METRICS.json` `audit.failures`, `transcripts/verification/media.json`.

## 7. Interactive playback was not watched

- Symptom: the build log says the GUI initialization branch was tested headlessly, and interactive desktop playback was not directly tested.
- Why it failed: the session's rule was to drive Blender headlessly.
- Fix: open. `transcripts/verification/startup_branch.json` is that headless GUI-init check: `"ok": true`, 367 objects, 14 cherries, OptiX. The saved path in the published copy is `castle.blend`. The original value was a temporary directory on the build machine. Scrubbing the timeline in the GUI is [COMMANDS.md](COMMANDS.md) step 2, and it is still the open clean-machine check in [REPRO-LOG.md](REPRO-LOG.md).
- Where it shows up: the final section of `transcripts/BUILD_LOG.md`, `transcripts/verification/startup_branch.json`.
