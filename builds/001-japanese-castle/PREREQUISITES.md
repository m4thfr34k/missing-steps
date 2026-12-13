# Prerequisites

Pick one path before you install anything else.

Recorded versions for the machine that produced the published film are in [VERSIONS.md](VERSIONS.md). This file is the checklist for a new machine.

## Path 1 — Run the finished script (~1 minute)

About one minute once Blender 5.3.1 is installed. This path runs the script already in the repository. It rebuilds the scene and opens it in Blender.

You need:

- **Blender 5.3.1**, on `PATH` as `blender`, or at `/usr/local/bin/blender`. Install notes are in Path 2, item 1, if `blender --version` does not report 5.3.1.
- **git**, to clone this repository.

From any directory:

```bash
git clone https://github.com/m4thfr34k/missing-steps.git
cd missing-steps
```

Then run [COMMANDS.md](COMMANDS.md) steps 1 and 2 from the repository root. Those two commands are:

```bash
# Step 1. Headless rebuild. Writes builds/001-japanese-castle/src/castle.blend.
/usr/local/bin/blender -b --python builds/001-japanese-castle/src/build_castle.py

# Step 2. Open the GUI on the camera, ready to scrub.
/usr/local/bin/blender --python builds/001-japanese-castle/src/build_castle.py
```

Expected for step 1: exit code 0, and a line that starts with `@@JSON@@` and includes `"ok": true`, `"objects": 367`, and `"cherries": 14`. Step 2 leaves the viewport on the camera. Marker frames, playback keys, and what a CPU run prints for the device are in [COMMANDS.md](COMMANDS.md).

The published film and stills are already in [`media/`](media/). Path 1 rebuilds the scene and opens it.

## Path 2 — Reproduce the full AI agent build from scratch (~15 minutes)

About 15 minutes of agent time after the checklist below is in place. The published session was 13m 52s of active runtime and cost $7.44. Downloading Blender and the skill repositories is extra the first time, and depends on your connection.

This path is how you run [PROMPTS.md](PROMPTS.md): paste the castle brief into an agent and let the builder/judge gauntlet run. Clone this repository if Path 1 has not already done it. You read the prompt from that clone. The agent's working folder is a different, empty directory (section 7).

```bash
git clone https://github.com/m4thfr34k/missing-steps.git
cd missing-steps
```

Work the list in order. The 30-second check at the end is there so a missing binary fails before the agent spends a session on it.

### 1. Blender 5.3.1

Install Blender 5.3.1 and put the `blender` binary on `PATH`, or at `/usr/local/bin/blender`. That absolute path is what [COMMANDS.md](COMMANDS.md) and the prompt's `## Environment` block both use.

The 5.3 release archive is <https://www.blender.org/download/releases/5-3/>. Unpack the official archive. A `blender` binary that is already on `PATH` is enough: use that path in place of `/usr/local/bin/blender` in the commands and in the prompt. To match the published path, link the unpacked binary (replace the unpack path with yours):

```bash
sudo ln -sfn /path/to/blender-5.3.1/blender /usr/local/bin/blender
/usr/local/bin/blender --version
```

Expected: the version line contains `Blender 5.3.1`. The published binary was `/usr/local/bin/blender`, build hash `6dba84d904e6`.

A GPU is optional. This run used Cycles on OptiX with an NVIDIA GeForce RTX 3080 Ti, which makes the final render fast (1.136 s/frame in `transcripts/verification/film.json`). CPU Cycles also builds the scene and renders it. [COMMANDS.md](COMMANDS.md) step 1 still exits 0. The device field then names whatever Cycles selected.

### 2. Python 3 and uv

**Python 3.12 or newer** is the recommendation. The headless runner is started with `python3`. This run used Python 3.12.3 at `/usr/bin/python3`. Blender's bundled Python is the interpreter for `build_castle.py`. The host `python3` is the interpreter for `run_in_blender.py`.

On Ubuntu 24.04, the system `python3` is already 3.12. On another OS, install Python 3.12 or newer so `python3 --version` reports it.

**`uv`** installs the Python helper packages used when rendering and encoding video. The original audit ran `uv run --no-project --with av --with pillow` (`av` and `pillow`). The `uv` version on that machine was not recorded.

Install `uv` with the official installer, then open a new shell so it is on `PATH`. The installer and the other install methods are documented at <https://docs.astral.sh/uv/getting-started/installation/>.

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 3. An AI coding agent

Any harness that can read local skill files, run shell commands, and spawn subagents for the builder/judge loop. Examples: Codex Desktop, Codex CLI, Claude Code, Cursor.

This run used Codex Desktop with `gpt-6.3-astra` at medium effort. The model id and the effort setting are in [VERSIONS.md](VERSIONS.md). The prompt tells the agent to use separate builder and judge subagents.

### 4. EL4CTEO/blender-skills

<https://github.com/EL4CTEO/blender-skills>

Install it into `~/.agents/skills/`. [PROMPTS.md](PROMPTS.md) loads each skill by that path. The headless runner is `blender-core/scripts/run_in_blender.py` inside EL4CTEO/blender-skills (`skills/blender-core/scripts/run_in_blender.py` in that checkout).

The prompt names these 14 Blender skills, in this order:

- `blender-core`
- `blender-scene-setup`
- `blender-hardsurface-modeling`
- `blender-geometry-nodes`
- `blender-environment-kits`
- `blender-pbr-materials`
- `blender-animation`
- `blender-stylized-npr`
- `blender-camera-framing`
- `blender-lighting-lookdev`
- `blender-time-of-day`
- `blender-compositing`
- `blender-rendering`
- `blender-asset-qa`

The published machine had the full skill set installed (32 names starting with `blender-`) and loaded these 14. The command below is the full install, which matches that machine. A smaller install still has to include every name in the list, and `blender-core` has to include `scripts/run_in_blender.py`.

The installer symlinks each skill into `~/.agents/skills/`. Keep the checkout. `--agent agents` is the directory Codex reads, and it is the directory the prompt names. Cursor's own skill directory is `~/.cursor/skills`. Use `--agent agents` for this prompt either way.

```bash
mkdir -p ~/src
git clone https://github.com/EL4CTEO/blender-skills.git ~/src/blender-skills
bash ~/src/blender-skills/install/install.sh --agent agents
```

Expected: a line that starts with `installed`, names your `.agents/skills` directory, and ends with `(agents)`. The script prints the absolute path, for example `installed 32 skills -> /home/you/.agents/skills (agents)`. The count is however many skills that revision ships.

### 5. obra/superpowers

<https://github.com/obra/superpowers>

This build uses one skill from that repository: `verification-before-completion`. The prompt loads `~/.agents/skills/verification-before-completion/SKILL.md`.

```bash
git clone --depth 1 https://github.com/obra/superpowers.git ~/src/superpowers
mkdir -p ~/.agents/skills/verification-before-completion
cp -a ~/src/superpowers/skills/verification-before-completion/. ~/.agents/skills/verification-before-completion/
```

If you use Claude Code, copy the same folder into `~/.claude/skills/` as well:

```bash
mkdir -p ~/.claude/skills/verification-before-completion
cp -a ~/src/superpowers/skills/verification-before-completion/. ~/.claude/skills/verification-before-completion/
```

A harness plugin can install Superpowers under that harness's own plugin path. The prompt in this build reads the folder above, so copy it there as well.

### 6. Verify every prerequisite (~30 seconds)

Run this before you paste [PROMPTS.md](PROMPTS.md). From any directory:

```bash
blender --version
python3 --version
which uv
ls ~/.agents/skills/
python3 ~/.agents/skills/blender-core/scripts/run_in_blender.py --which
```

Expected:

- `blender --version` includes `Blender 5.3.1`. If `blender` is not on `PATH`, `/usr/local/bin/blender --version` is the same check.
- `python3 --version` is 3.12 or newer.
- `which uv` prints a filesystem path.
- `ls ~/.agents/skills/` lists every skill in item 4, plus `verification-before-completion`. A full blender-skills install also lists the other `blender-*` directories.
- `--which` prints one path and exits 0. That path is the Blender the runner will launch. Confirm it is 5.3.1 by running `--version` on that binary. A missing Blender prints a JSON line containing `Blender not found` and exits 2. Install Blender, or set `BLENDER_EXE` to the 5.3.1 binary, and run `--which` again.

If `--which` names a different Blender, set `BLENDER_EXE` to the 5.3.1 binary before you paste the prompt. The runner checks `BLENDER_EXE` first. Change the Blender path in the prompt's `## Environment` block to that same binary.

### 7. How to proceed

1. Create an empty working folder and point the harness at it. The agent writes `build_castle.py`, `castle.blend`, and `renders/` there.

   ```bash
   mkdir -p ~/castle-build
   ```

2. Run the commands in section 6. Match each expected result before you paste the prompt.
3. In this clone, open [PROMPTS.md](PROMPTS.md) and copy prompt 1, "Build the castle" (the text inside the fence). In `## Environment`, change the Blender path if yours is not `/usr/local/bin/blender`. Change the GPU line if your GPU is not an RTX 3080 Ti. For a CPU render, say to use Cycles on the CPU. Prompt 2 in that file is the original session's later sandbox note. The brief to paste for a new run is prompt 1.
4. Paste the prompt into the harness and let the builder/judge gauntlet run. The prompt asks for separate builder and judge subagents, a numbered `renders/pass-XX/` folder per pass, and a final check that follows `verification-before-completion`.
5. When the session finishes, inspect `build_castle.py`, `castle.blend`, and `renders/` in the working folder. The prompt's deliverables also include `renders/final/` stage stills and `renders/final/final_timeline.mp4`.

Compare what you get with [`media/Dusk.png`](media/Dusk.png) and [`media/final_timeline.mp4`](media/final_timeline.mp4). Report the run, including a successful one, with the [Repro report](https://github.com/m4thfr34k/missing-steps/issues/new?template=repro-report.yml).
