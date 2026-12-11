# The Missing Steps

Impressive AI demos usually show the result and skip the process. This repo
rebuilds them and publishes everything needed to get the same result:

- every prompt, verbatim, in order
- every command, copy-paste ready
- exact versions: OS, tools, models, settings
- time and cost
- what broke, and what fixed it
- a clean-machine re-run, so you know it works

Built on Linux. Personal projects, on personal time. Opinions are my own.

No build has been published yet. The table below stays on "coming soon" until
the first one is reproduced and written up. Posts from the series are on X:
[@daniel_charp](https://x.com/daniel_charp).

## Builds

| # | Build | Result | Time | Cost | Repro |
|---|---|---|---|---|---|
| 001 | _coming soon_ | | | | |

## How to use a build

1. Open the build's `README.md` and check `VERSIONS.md` against your setup.
2. Follow `COMMANDS.md` and `PROMPTS.md` in order.
3. Compare what you get with the clip or screenshot in that build's README.
4. Open a [Repro report](https://github.com/m4thfr34k/missing-steps/issues/new?template=repro-report.yml): what worked, or the step where you got stuck.

## What "one prompt" means here

If a demo claims "one prompt", each build says whether that was true, how many
follow-up prompts it really took, and how many runs I discarded.

## Repo layout

One folder per build, copied from [`_template/`](_template/):

| File | What it holds |
|---|---|
| `README.md` | Result, time, cost, and whether a clean machine reproduced it |
| `PROMPTS.md` | Every prompt, verbatim, in order, with the outcome |
| `COMMANDS.md` | Every command, copy-paste ready |
| `VERSIONS.md` | OS, kernel, runtimes, tools, model IDs, settings, date |
| `WHAT-WENT-WRONG.md` | Dead ends, and the fix for each |
| `REPRO-LOG.md` | A clean-machine re-run: date, who, pass or fail |
| `transcripts/` | Raw session logs, with secrets removed |

[`builds/`](builds/) is empty on purpose. Start a folder from the repository root:

```bash
scripts/new-build.sh 001-short-name
```

A large build may later move to its own repository. This index will link to it.

## Rules

- Credit the original demo and link the author. Write down the steps the demo skipped.
- Do not copy someone else's assets or code unless the licence allows it. Check the licence of every model, texture, and pack a build uses.
- Run [`scripts/check-secrets.sh`](scripts/check-secrets.sh) before every commit and before every push. Prompts, transcripts, and shell history leak API keys easily.
- Report a reproduction, including a successful one, with the Repro report issue template. Those reports are the proof that a build can be repeated.

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to file a report.

## Licence

The text and code in this repository are [MIT](LICENSE).

Third-party assets, models, and textures keep their own licences. Each build
notes those separately.
