# Prerequisites

> Template. Replace every TODO from a real run. Keep the two paths at the top, before any install detail. Path 1 is the short way to run what this build already published. Path 2 is the way to repeat the agent session. Delete this line before you publish the folder.

Pick one path before you install anything else.

Recorded versions for the machine that produced the published result stay in [VERSIONS.md](VERSIONS.md). This file is the checklist for a new machine. Do not paste install steps into VERSIONS.md.

## Path 1 — TODO: short name (~TODO: time)

TODO: one sentence on who this path is for, and how long it takes once the tools below are installed.

You need:

- **TODO: tool and exact version.** TODO: the binary name on `PATH`, or the absolute path the commands use.
- **git**, to clone this repository.

```bash
git clone https://github.com/m4thfr34k/missing-steps.git
cd missing-steps
```

Then follow [COMMANDS.md](COMMANDS.md) steps TODO–TODO.

```bash
# TODO: the commands those steps actually contain
```

Expected: TODO: what exit code and what output mean it worked.

## Path 2 — TODO: full name (~TODO: time)

TODO: one sentence on who this path is for. State the published session's time and cost, and say that downloading tools is extra the first time.

This path is how you run [PROMPTS.md](PROMPTS.md). Work the list in order. Verification stays near the end, before the steps that paste the prompt.

### 1. TODO: tool name and version

TODO: where to get it, the path the prompt and COMMANDS.md use, and what is optional (GPU, for example).

```bash
# TODO: the install or version command
```

Expected: TODO.

### 2. TODO: next tool

Copy the heading above for each remaining tool, runtime, package manager, and skill. Number them in the order a new reader installs them.

For a skill repository, name the URL, the directory it has to land in, every skill [PROMPTS.md](PROMPTS.md) loads, and the command that puts the files there.

### 3. Verify every prerequisite (~30 seconds)

Run this before you paste [PROMPTS.md](PROMPTS.md).

```bash
# TODO: one command per prerequisite, copy-paste ready.
# Cover each tool version, each skill directory, and any runner the prompt calls.
```

Expected:

- TODO: what each command prints when the prerequisite is in place.

### 4. How to proceed

1. TODO: create the empty working folder the agent writes into, and name the files it should leave there.
2. Run the commands in the verification section. Match each expected result before you paste the prompt.
3. TODO: which prompt in PROMPTS.md to copy, and which lines to edit when the reader's machine differs (paths, GPU, model).
4. TODO: paste it into the harness and what the session is supposed to do unattended.
5. TODO: which files to inspect when the session finishes, and which media in this folder to compare against.
