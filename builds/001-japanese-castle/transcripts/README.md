# Transcripts

Redacted session records for this build. `scripts/missing_steps_prep.py` wrote the three report files. Local home-directory and media-volume paths in those reports were already replaced with `<HOME>` and `<DEV>` before they were copied here.

Before you commit a log:

- Remove API keys, tokens, passwords, cookies, and authorization headers.
- Remove account identifiers and hostnames you do not want public.
- Replace a removed value with REDACTED and name the kind of value.
- Run `scripts/check-secrets.sh` from the repository root.

| File | What it is |
|---|---|
| `METRICS.json` | Audit, tokens, cost, code, scene, and pass metrics |
| `VERSIONS.json` | OS, GPU, Blender, Python, Codex CLI, skills |
| `BUILD_LOG.md` | The readable report, including both prompts and the judge notes |
| `verification/build.json` | Headless rebuild: ok, 367 objects, 14 cherries |
| `verification/reopen.json` | Fresh open: frame range, markers, object types |
| `verification/startup_branch.json` | Headless GUI-init check |
| `verification/scene_audit.json` | Final scene audit |
| `verification/qa_check.json` | Standard QA |
| `verification/qa_extended.json` | Extended QA at the 750,000-triangle limit |
| `verification/framing.json` | 240 camera samples |
| `verification/stills.json` | Cycles stills, 2.955 s/image |
| `verification/film.json` | Cycles film, 1.136 s/frame |
| `verification/media.json` | File counts and the movie probe |

Paths in `verification/build.json`, `stills.json`, and `film.json` are relative to the original project directory (`castle.blend`, `renders/final/...`). `startup_branch.json` originally recorded a save under a temporary directory. The published `saved` value is `castle.blend`.
