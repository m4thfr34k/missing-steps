# 001. Japanese castle

A procedural Japanese castle and its grounds, animated through four construction stages and dusk. One Python file builds the scene in headless Blender. No reference image, downloaded model, or image texture was used.

## Start here

> Read [PREREQUISITES.md](PREREQUISITES.md) before you install anything or run a command.
>
> - **Path 1 — Run the finished script (~1 minute).** Blender 5.3.1 and git. Then [COMMANDS.md](COMMANDS.md) steps 1–2.
> - **Path 2 — Reproduce the full AI agent build from scratch (~15 minutes).** Every tool and skill is listed in that file. Then paste the prompt in [PROMPTS.md](PROMPTS.md).

Result: a 10 second film at 1920×1080 and 24 fps, plus five stage stills, in [`media/`](media/). The generated `castle.blend` is gitignored. [`src/build_castle.py`](src/build_castle.py) writes it beside itself. The original unpublished blend was 5,646,009 bytes.

Original demo reproduced: inspired by [@0x_kern](https://x.com/0x_kern)'s duel post, <https://x.com/0x_kern/status/2131855780139905462>. The rebuild followed the written brief in [PROMPTS.md](PROMPTS.md).

| | |
|---|---|
| Date | 2026-12-12 local (UTC−05:00). Session 2026-12-13 01:17:43Z to 01:31:54Z |
| OS and kernel | Ubuntu 24.04.5 LTS, Linux 7.0.0-44-generic, x86_64 |
| Hardware | 16 CPUs (model not recorded). NVIDIA GeForce RTX 3080 Ti, driver 595.99.02, 12288 MiB. RAM not recorded |
| Tool and version | Blender 5.3.1 (`6dba84d904e6`), Python 3.12.3, Codex CLI 0.177.3 on PATH (0.177.1 in the rollouts) |
| Model IDs and settings | Codex Desktop, `gpt-6.3-astra`, medium effort. 15 skills loaded: 14 of the 32 Blender skills in [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills), plus [obra/superpowers](https://github.com/obra/superpowers) `verification-before-completion` |
| Total time (hands-on / elapsed) | 13m 52s reported active runtime / 14m 10s audit window |
| Cost | $7.44 API equivalent at published `gpt-6.3-astra` rates. $87.07 with caching off (91% saved). About 1% of the $100 ChatGPT plan. Weekly window 95% to 96% |
| Sessions / prompts | 1 session, 2 user prompts, 6 subagents (4 builders, 2 independent judges) |
| One-shot? | No. One build prompt, then four autonomous gauntlet passes. The second user message was a sandbox note after the builders had started, not a human re-prompt |
| Runs discarded | None. The gauntlet kept passes 1–4 on its own |
| Clean-machine repro | Not run yet. The build machine's headless reopen is in [REPRO-LOG.md](REPRO-LOG.md) |

## Result

[Final timeline, 1920×1080, 24 fps, 10 s](media/final_timeline.mp4)

<video src="media/final_timeline.mp4" controls width="960"></video>

`media/final_timeline.mp4` is H.264, `yuv420p`, 240 frames, 10.0 s, 6,304,675 bytes. Cycles on OptiX rendered the film at 1.136 s/frame and the five stills at 2.955 s/still. Both figures are from `transcripts/verification/film.json` and `stills.json`.

Timeline markers, from `transcripts/verification/reopen.json`:

| Marker | Frame | Still |
|---|---:|---|
| Sketch | 1 | [Sketch](media/Sketch.png), rendered frame 45 |
| Massing | 49 | [Massing](media/Massing.png), rendered frame 88 |
| Detail | 89 | [Detail](media/Detail.png), rendered frame 129 |
| Built | 133 | [Built](media/Built.png), rendered frame 188 |
| Dusk | 191 | [Dusk](media/Dusk.png), rendered frame 235 |

![Dusk, frame 235, the castle lit and the cherries in bloom](media/Dusk.png)

![Sketch, frame 45](media/Sketch.png)

![Massing, frame 88](media/Massing.png)

![Detail, frame 129](media/Detail.png)

![Built, frame 188](media/Built.png)

Pass 1 and Pass 4 review shots, 1024×1024, from the autonomous gauntlet in prompt 1. Daniel sent that prompt. The orchestrator, the builder subagents, and the independent judges ran passes 1–4 with no human re-prompt between them. Prompt 1 asked for `review_shots --mode solid`, saved as `review.png`. Pass 1's scene audit reported 23 issues. Pass 4 is the independent judge's approval. Extended geometry QA, run with a 750,000-triangle limit because standard `qa_check` skips z-fighting and floating above 300,000 triangles, went from 18 errors on Pass 2, to 1 error on Pass 3 (reed beds), to 0 errors on Pass 4.

![Pass 1 review](media/pass-01-review.png)

![Pass 4 review](media/pass-04-review.png)

Headline measurements from `transcripts/METRICS.json`: 1,666 lines in `build_castle.py` (1,526 code, 47 functions, 1 class), 367 objects (134 mesh, 209 curve, 23 light, 1 camera), 14 cherry trees, 290,720 verts, 266,746 faces, 473,668 tris, frames 1–240 at 24 fps.

## Steps in one screen

The four steps below are Path 1 in [PREREQUISITES.md](PREREQUISITES.md). Path 2 in that file is the full agent run.

1. Check [VERSIONS.md](VERSIONS.md). You need Blender 5.3.1.
2. From the repository root, run the headless rebuild in [COMMANDS.md](COMMANDS.md). It writes `src/castle.blend` and prints object and cherry counts.
3. Launch the same script in the Blender GUI, go to frame 1, and play the timeline.
4. Compare what you see with `media/Dusk.png` and `media/final_timeline.mp4`.

- [PREREQUISITES.md](PREREQUISITES.md): tools, skills, and the two ways to start
- [PROMPTS.md](PROMPTS.md): both user prompts, verbatim
- [COMMANDS.md](COMMANDS.md): the rebuild command and the GUI scrub command
- [VERSIONS.md](VERSIONS.md): OS, Blender, model, skills, date
- [WHAT-WENT-WRONG.md](WHAT-WENT-WRONG.md): the four autonomous gauntlet passes, and the fixes
- [REPRO-LOG.md](REPRO-LOG.md): what a clean-machine pass is, and the original headless check
- [transcripts/](transcripts/): `METRICS.json`, `VERSIONS.json`, `BUILD_LOG.md`, and `verification/`
- [src/](src/): `build_castle.py`
- [media/](media/): stills, review shots, and the film

## Third-party licences

The scene is procedural Python. No model, texture, or pack was downloaded.

The run loaded skills from a local checkout. Those skills are not copied into this repository:

- [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills): 32 Blender skills were installed, and 14 of them were loaded.
- [obra/superpowers](https://github.com/obra/superpowers): `verification-before-completion` was loaded.

Install paths for a new machine are in [PREREQUISITES.md](PREREQUISITES.md).

`transcripts/VERSIONS.json` lists every installed skill name. It does not record the licence text of those repositories.

`src/build_castle.py` is covered by the repository [MIT licence](../../LICENSE).
