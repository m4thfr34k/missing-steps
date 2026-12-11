#!/usr/bin/env bash
# Scan this repo with gitleaks before a commit or a push.
# Exits 0 when no secret is found.
# Exits 1 when gitleaks is missing or when it reports a leak.
# Leak text is redacted. If gitleaks is missing, the script exits 1.

set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

if ! command -v gitleaks >/dev/null 2>&1; then
  cat >&2 <<'EOF'
gitleaks is not installed, so this scan cannot run.

Install it, then run this script again:
  https://github.com/gitleaks/gitleaks#installing

Prompts, transcripts, and shell history leak API keys easily.
Do not push without a scan.
EOF
  exit 1
fi

# Commits already in the repository, including the ones about to be pushed.
gitleaks detect --source "$root" --redact --no-banner --verbose

# Files on disk, including anything not committed yet.
# This includes gitignored files such as .env. gitleaks' own defaults skip
# .git and dependency folders such as node_modules.
gitleaks detect --no-git --source "$root" --redact --no-banner --verbose
