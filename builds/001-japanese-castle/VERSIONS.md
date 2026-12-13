# Versions

Recorded on the machine that produced the published result, in `transcripts/VERSIONS.json` at 2026-12-12T20:53:23-05:00. The prep script that wrote that file is [`scripts/missing_steps_prep.py`](../../scripts/missing_steps_prep.py).

Leave out account identifiers, email addresses, and hostnames that name a person. The copy in `transcripts/` already uses `<HOME>` for the skills directory.

| Piece | Value |
|---|---|
| Date of the run | 2026-12-12 local (UTC−05:00). Audit span 2026-12-13T01:17:43.798220Z to 2026-12-13T01:31:54.011799Z |
| OS | Ubuntu 24.04.5 LTS, x86_64 |
| Kernel (`uname -r`) | 7.0.0-44-generic |
| CPU / GPU | 16 CPUs, model not recorded. NVIDIA GeForce RTX 3080 Ti, driver 595.99.02, 12288 MiB |
| RAM | Not recorded |
| Shell | Not recorded |
| Language runtimes | Python 3.12.3 (`/usr/bin/python3`). Blender 5.3.1's bundled Python is the interpreter for `build_castle.py` |
| Package managers | `uv` was on the machine. The audit ran `which uv` and `uv run --no-project --with av --with pillow`. The `uv` version was not recorded |
| Tools and versions | Blender 5.3.1 at `/usr/local/bin/blender`. Build hash `6dba84d904e6`, branch `blender-v5.3-release`, build date 2026-12-08 01:31:17, commit date 2026-12-07 15:20, platform Linux, type Release, system CMake. Codex CLI 0.177.3 on PATH. Rollout transcripts report Codex CLI 0.177.1. Originator: Codex Desktop |
| Model IDs | `gpt-6.3-astra` on the main thread and 6 subagents. `codex-auto-review` on 3 discovered guardian threads |
| Model settings | Main and subagents: medium effort. Guardian threads: low effort. Temperature, max tokens, and other sampling settings were not recorded |
| Plan or quota that changed the result | ChatGPT $100 plan. Recorded note: about 1% of plan usage. Weekly rate-limit window (10080 minutes) moved from 95% to 96%. `plan_type` in the audit is `prolite` |

`build_castle.py`: 1,666 lines, 1,550 non-blank, 1,526 code, 18 comment-only, 47 functions, 1 class, 61,089 bytes. SHA-256 `d929810bae84731626022cd4b6c2c36a67aea415d2a5a137025a50907c796379`.

Render settings from the script and the verification JSON: Cycles, 1920×1080, 64 samples, AgX, look `AgX - Medium High Contrast` in the script, view `AgX` in `stills.json` and `film.json`. Final device: OptiX on the RTX 3080 Ti. Stills 2.955 s/image. Film 1.136 s/frame.

## Skills loaded

15 skills were referenced, once each:

- `blender-animation`
- `blender-asset-qa`
- `blender-camera-framing`
- `blender-compositing`
- `blender-core`
- `blender-environment-kits`
- `blender-geometry-nodes`
- `blender-hardsurface-modeling`
- `blender-lighting-lookdev`
- `blender-pbr-materials`
- `blender-rendering`
- `blender-scene-setup`
- `blender-stylized-npr`
- `blender-time-of-day`
- `verification-before-completion`

34 skill directories were installed under the redacted skills path in `transcripts/VERSIONS.json`. 32 of those names start with `blender-`. The other two are `hf-cli` and `verification-before-completion`. The full name list and the Blender C and C++ build flags are in that JSON file.

## How these were captured

`scripts/missing_steps_prep.py` wrote `transcripts/VERSIONS.json` at 2026-12-12T20:53:23-05:00. The fields above are that file, plus the audit timestamps and the code metrics in `transcripts/METRICS.json`. A separate `uname` transcript was not saved. The kernel string in the JSON is `7.0.0-44-generic`.
