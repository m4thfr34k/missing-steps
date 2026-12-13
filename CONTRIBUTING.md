# Contributing

A reproduction report is the useful contribution. A note that says a build
worked is as useful as one that says where it stopped.

## Report a reproduction

1. Read that build's `README.md`, `PREREQUISITES.md`, `VERSIONS.md`, and the step you stopped on.
2. Open a [Repro report](https://github.com/m4thfr34k/missing-steps/issues/new?template=repro-report.yml).
3. Name the build folder, say whether it worked, and name the step if it did not.
4. Include your OS and versions when they differ from `VERSIONS.md`.
5. Leave out API keys, tokens, passwords, cookies, and account identifiers.

The first write-up is [001-japanese-castle](builds/001-japanese-castle/).
Name that folder, or a later one, in the report.

## Fixes

Pull requests that correct a command, a version, or a wording error are
welcome. Keep the change to that fix.

I add new builds from `_template/`, after a real run, so the series stays a
record of what actually happened. Open an issue if you want a demo considered.

## Rules

- Credit the original demo and link the author.
- Do not copy someone else's assets or code unless the licence allows it. Check every model, texture, and pack.
- This is a personal project, done on personal time. Do not add employer material: no internal tools, tickets, logs, or screenshots from work.
- Run `scripts/check-secrets.sh` before you commit and before you push. It uses [gitleaks](https://github.com/gitleaks/gitleaks). If gitleaks is not installed, the script exits with an error on purpose.

To scan on every push, from the repository root:

```bash
chmod +x scripts/check-secrets.sh
ln -sf ../../scripts/check-secrets.sh .git/hooks/pre-push
```

The script follows that symlink back to the repository before it scans. A copy of the hook under `.git/hooks/` uses the worktree Git reports instead.

## Start a build folder

An agent working in a clone follows [AGENTS.md](AGENTS.md) for the branch, the gauntlet, and the scan. [CLAUDE.md](CLAUDE.md) points at that file.

From the repository root:

```bash
scripts/new-build.sh 001-short-name
```

That copies `_template/` to `builds/001-short-name/`, including `PREREQUISITES.md`.
`scripts/new-build.sh` copies the template directory as a whole, so a
`PREREQUISITES.md` in `_template/` is included on its own. Replace every `TODO`
from the run you actually did, including the two paths in that file. Leave the
folder uncommitted while the fields are still empty, and add a row to the index
in `README.md` only when the write-up is real.
