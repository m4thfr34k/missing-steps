# AGENTS.md

Standing instructions for an AI coding agent starting a new build in a clone of this repository. Read this before you branch, scaffold, or commit.

A build is a record of what actually happened. Replace every `TODO` from a real run. The README rules still apply: credit the original demo and link the author, copy third-party assets or code only when the licence allows it, leave employer material out, and scan before every commit and every push.

## Build setup and branching

Start from current `main`.

1. Create a branch off `main` named `build/NNN-<slug>`, for example `build/002-short-name`.

```bash
git checkout main
git pull origin main
git checkout -b build/002-short-name
```

2. From the repository root, scaffold the build folder. The script takes one argument:

```bash
./scripts/new-build.sh 002-short-name
```

The argument is three digits, a hyphen, then lowercase words separated by hyphens (`001-short-name`). It must match `^[0-9]{3}-[a-z0-9]+(-[a-z0-9]+)*$` and stay at or under 60 characters. The script copies `_template/` to `builds/002-short-name/` and sets the build number on the first line of that folder's `README.md`. If `builds/002-short-name` already exists, the script exits and leaves it alone.

3. Keep published artifacts inside that folder:

- `src/` — code written for this build
- `media/` — the clip or screenshots a reader compares against the README
- `transcripts/` — redacted logs, `METRICS.json`, `VERSIONS.json`, `BUILD_LOG.md`, and verification JSON

The template also places the write-up at the build root: `README.md`, `PREREQUISITES.md`, `PROMPTS.md`, `COMMANDS.md`, `VERSIONS.md`, `WHAT-WENT-WRONG.md`, and `REPRO-LOG.md`. Fill those in. Do not invent extra top-level files to hold the same facts.

The working project, where the session runs, may sit outside this repo. That project holds `.codex-audit.jsonl` and the pass folders the prep script reads. Copy the durable, redacted result into `builds/NNN-<slug>/`. Do not commit the working project itself.

4. Do not commit any of the following:

- Secrets: API keys, tokens, passwords, cookies, authorization headers, and account identifiers. Replace a removed value with `REDACTED` and name the kind of value.
- Personal paths, local usernames, email addresses, and hostnames that name a person.
- `.codex-audit.jsonl`. The prep script reads it. `.gitignore` already excludes it.
- `.aws/`, `.agents/`, and `.codex/`.
- Large generated binaries that `COMMANDS.md` rebuilds from `src/`. `*.blend` and `*.blend1` are gitignored because a saved blend embeds the absolute path of the machine that wrote it. Rebuild the blend from `COMMANDS.md`.

Do commit the compressed result in `media/` after the metadata strip below. GitHub warns above 50 MB and rejects a file above 100 MB.

Leave the build folder uncommitted while any template field is still `TODO`. Add the index row only when the write-up is real.

## Workflow and gauntlet loop

### 1. Requirements first

Write the requirements and the completion criteria before you write code. That note is requirements only. Each item is an observable outcome a stranger can check. Constraints the user stated are requirements. Leave out commentary, rationale, and a list of excluded items.

### 2. Deterministic and reproducible

Fix every random seed. Script every step. A clean machine reproduces the result from `COMMANDS.md`. Clean means a new user account, container, or VM that did not already have this project's dependencies, caches, or chat history.

### 3. Builder and independent judge

Use working builder subagents to implement and iterate. Use separate independent judge subagents to review each pass. A judge inspects the actual rendered or generated outputs and the verification artifacts against the requirements. A judge cannot edit code.

### 4. Preserve every pass

Save each pass's outputs and review artifacts in a new numbered folder. Do not overwrite or delete an earlier pass.

Use `renders/pass-01/`, `renders/pass-02/`, and so on inside the working project. `scripts/missing_steps_prep.py` counts only directories matching `renders/pass-*` under `--project-dir`. It reads `qa_check.json`, `qa_extended.json`, `scene_audit.json`, `render_batch.json`, and `camera_frame.json` in each one. Final stills and video belong in `renders/final/`. Verification JSON belongs in `renders/verification/`.

`passes/pass-01/`, `passes/pass-02/`, and so on is the same rule when you are naming the archive yourself. If the gauntlet wrote `passes/pass-XX/` and you still want those passes in `METRICS.json`, copy them to `renders/pass-XX/` before the prep script runs, and keep the originals.

Loop until every automated check passes and an independent judge approves with 0 blocking errors. Keep the failing passes. They are the content of `WHAT-WENT-WRONG.md`.

### 5. Honest verification

Verify every claim against the command output you just ran and the artifact you saved. Do this before you call the build done.

Say which passes were autonomous and which were human-driven. Autonomous means the orchestrator, the builder subagents, and the judge subagents ran the pass with no person reviewing it and sending the next prompt. Human-driven means a person tested a pass, spotted an error, and sent a follow-up. Record a user message that did not review a pass in `PROMPTS.md`, and say what it did not do. Do not call that message a gauntlet pass.

If a check was skipped, say it was skipped and name the limit. If a value was not recorded, write `not recorded`.

## Data and artifacts

Copy every figure from a command, a saved file, or the prep script. That is the whole standard: 100% verified. Do not estimate a value the artifacts do not contain. The prep script's API cost is already labeled an estimate; copy the figure it wrote and keep that label. Do not replace it with a rounder number you calculated yourself.

### `PREREQUISITES.md`

Keep both paths at the top, before any install detail. Path 1 runs the finished code. Path 2 reproduces the session from `PROMPTS.md`.

For each path, name every prerequisite tool, every skill repository, the install command, and a short verification command. For a skill repository, name the URL, the directory it has to land in, every skill `PROMPTS.md` loads, and the command that puts the files there. The expected output sits next to the command that produces it.

Versions of the machine that produced the published result stay in `VERSIONS.md`. Do not paste install steps into `VERSIONS.md`.

### `PROMPTS.md`

Every user prompt, verbatim, in the order it was sent, including prompts that failed. If you edited a prompt and sent it again, keep both copies. Do not rewrite a prompt after the fact so it looks cleaner than what you sent.

Store each prompt as clean, unescaped, copy-pasteable Markdown in a `text` fence. No line ends in a backslash. No escaped punctuation. No HTML entities such as `&#x20;`. If the audit stored those escapes, publish the unescaped prompt and say so, as build 001 does. Character and line counts, when you publish them, are the stored string's counts.

### `COMMANDS.md`

Every command, in the order a clean machine runs them, with the real flags and the expected output. A command that only makes sense after a prompt names that prompt number. Commands that failed belong in `WHAT-WENT-WRONG.md`. This file is the path that works.

Where a command needs a secret, show the variable name and where it comes from. Do not write the value.

### `VERSIONS.md` and `transcripts/VERSIONS.json`

Exact OS, kernel (`uname -r`), CPU, GPU and driver, tool and runtime versions, model IDs, effort settings, and loaded skills. Also the date, RAM, and shell when you measured them. `transcripts/VERSIONS.json` is the prep script's manifest. `VERSIONS.md` is that file written for a reader. If the markdown and the JSON disagree, fix the markdown.

Leave out account identifiers, email addresses, and hostnames that name a person. The prep script rewrites a home-directory prefix to `<HOME>`, a media-volume prefix to `<DEV>`, a macOS Users-directory prefix to `<HOME>`, and the local username to `<USER>`.

### `WHAT-WENT-WRONG.md`

Every gauntlet pass, every real failure, every blind spot, and the fix. For each one: symptom, why it failed (or `I don't know`), fix (or `abandoned`), where it shows up, and whether the pass was autonomous or human-driven. If nothing failed, say so in one line. Do not invent a failure.

### `REPRO-LOG.md`

Clean-machine repro status, the verification outputs that define pass for this build, and the token and cost accounting from `transcripts/METRICS.json`. Copy `tokens.combined_linked`, `tokens.combined_including_discovered` when it is present, and `api_cost_estimate` for the linked run and the discovered run when it is present. Keep the script's label on the cost: it is an API-rate estimate, not a receipt.

Do not mark pass until you have seen the result this file defines. Say whether the row is the clean-machine re-run or a headless check on the build machine.

### Prep script

`scripts/missing_steps_prep.py` is Python 3.8+ with the standard library only. Do not add packages to run it. From the repository root, point it at the working project and write the three redacted files into the build's `transcripts/` directory:

```bash
python3 scripts/missing_steps_prep.py \
  --project-dir path/to/project \
  --out-dir builds/002-short-name/transcripts
```

`--project-dir` defaults to `.`. `--out-dir` defaults to `<project-dir>/missing_steps_report`. Pass `--out-dir` so the files land in `builds/NNN-<slug>/transcripts/`. The command writes redacted `METRICS.json`, `VERSIONS.json`, and `BUILD_LOG.md`.

`--project-dir` is the working project: the directory that contains `.codex-audit.jsonl`, `renders/pass-*`, `renders/final/`, and `renders/verification/`. It is often outside this repo. Do not commit `.codex-audit.jsonl`.

The script's stdout is not redacted. `Wrote` prints the absolute `--out-dir`. Do not paste that stdout into the repo. The three files it writes are the redacted copies. Read those.

Optional flags:

| Flag | What it does |
|---|---|
| `--audit-file` | Audit log. Default: `<project-dir>/.codex-audit.jsonl` |
| `--sessions-root` | Rollout sessions. Default: `~/.codex/sessions` |
| `--main-script` | Primary `.py` deliverable, relative to `--project-dir`. Default: a `build_*.py` in the project if one exists |
| `--effort` | Reasoning effort, written into the build log only when you pass it |
| `--elapsed` | Wall-clock you measured |
| `--plan` | Plan name, without an account id |
| `--usage-note` | Quota note you actually recorded |
| `--include-tokens` | Token accounting. On by default |
| `--no-tokens` | Skip token accounting |
| `--no-discover` | Do not scan `--sessions-root` for unlinked threads such as guardian. Leave discovery on unless you mean to omit them |
| `--prices-json` | JSON file that overrides the script's built-in prices |

Pass `--effort`, `--elapsed`, `--plan`, and `--usage-note` only with values you measured. Omit a flag you did not measure.

Copy `renders/verification/*.json` into `builds/NNN-<slug>/transcripts/verification/` when readers need the raw checks. The prep script also folds those files into `METRICS.json`.

## Pre-commit sanitization and repo updates

Do this before every commit and before every push, from the repository root.

1. Strip local paths from image metadata. Blender writes absolute paths into PNG `tEXt` chunks. A `zTXt` chunk is compressed, so a text search can miss a path inside it. Remove `tEXt`, `zTXt`, and `iTXt` chunks from every PNG you commit. The image data stays. When you did this, say so in that build's `media/README.md`, as build 001 does.

```bash
python3 - <<'PY'
import pathlib, struct, sys
root = pathlib.Path("builds")
sig = b"\x89PNG\r\n\x1a\n"
drop = {b"tEXt", b"zTXt", b"iTXt"}
changed = 0
for path in sorted(root.rglob("*.png")):
    data = path.read_bytes()
    if not data.startswith(sig):
        sys.exit("not a png: %s" % path)
    out = bytearray(sig)
    i, removed = 8, 0
    while i < len(data):
        if i + 8 > len(data):
            sys.exit("truncated: %s" % path)
        length = struct.unpack(">I", data[i:i + 4])[0]
        ctype = data[i + 4:i + 8]
        end = i + 12 + length
        if end > len(data):
            sys.exit("truncated: %s" % path)
        if ctype in drop:
            removed += 1
        else:
            out += data[i:end]
        i = end
    if removed:
        path.write_bytes(out)
        changed += 1
print("png files rewritten: %d" % changed)
PY
```

2. Replace absolute local paths in verification JSON with paths relative to the working project, such as `castle.blend` or `renders/final/film.mp4`. A save recorded under a temporary directory becomes the relative artifact name.

3. Replace every `TODO` in the build folder from the run you actually did, including both paths in `PREREQUISITES.md`.

4. Add a row to the Builds table in the root `README.md` when the write-up is real. Columns: number, link, result, time, cost, repro. Use the verified figures. Add the matching row to `builds/README.md`.

5. Run the secret scan:

```bash
./scripts/check-secrets.sh
```

The script runs gitleaks on commits and on the worktree, including gitignored files, and redacts leak text. It exits 0 when no secret is found. It exits 1 when gitleaks is missing or when it reports a leak. Install gitleaks before you rely on a pass: <https://github.com/gitleaks/gitleaks#installing>. The optional pre-push hook is in `CONTRIBUTING.md`.

6. Scan tracked files and binary metadata. The result you want is zero local usernames and zero home-directory, macOS Users-directory, or media-volume prefixes. This file and `scripts/missing_steps_prep.py` write those prefixes split, so a scan of the repository does not match the instructions. Join them in the shell:

```bash
./scripts/check-secrets.sh
git grep -n -e "/$(printf '%s' home)/" -e "/$(printf '%s' Users)/" -e "/$(printf '%s' media)/" -- . \
  && exit 1 || true
python3 - <<'PY'
import os, re, subprocess, sys
user = os.environ.get("USER") or os.environ.get("LOGNAME") or ""
files = subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0")
bad = []
user_rx = None
if len(user) >= 3:
    user_rx = re.compile(br"(?<![\w.-])" + re.escape(user).encode() + br"(?![\w-])")
for raw in files:
    if not raw:
        continue
    data = open(raw, "rb").read()
    if user_rx and user_rx.search(data):
        bad.append("username %s" % raw.decode())
    if not raw.endswith(b".png") or not data.startswith(b"\x89PNG\r\n\x1a\n"):
        continue
    i = 8
    while i + 8 <= len(data):
        length = int.from_bytes(data[i:i + 4], "big")
        kind = data[i + 4:i + 8]
        if kind in (b"tEXt", b"zTXt", b"iTXt"):
            bad.append("png %s %s" % (raw.decode(), kind.decode()))
        i += 12 + length
if bad:
    print("\n".join(bad))
    sys.exit(1)
print("username hits: 0")
print("png text chunks: 0")
PY
```

Search again for a hostname that names a person. A hit is a leak. Fix it and scan again.

## New build starter prompt

Daniel starts the next build from `main`, names the branch, scaffolds with the script, and pastes the requirements under that instruction. Replace `<slug>` with lowercase hyphenated words before you run it (`002-short-name`). The script rejects angle brackets.

```text
Start build 002-<slug> on a branch off main named build/002-<slug>.
Scaffold it with ./scripts/new-build.sh 002-<slug> and follow AGENTS.md.
Requirements:
<paste the build-specific requirements here>
```
