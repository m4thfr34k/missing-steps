#!/usr/bin/env bash
# Scan this repo with gitleaks before a commit or a push.
# Exits 0 when no secret is found.
# Exits 1 when gitleaks is missing or when it reports a leak.
# Leak text is redacted. If gitleaks is missing, the script exits 1.

set -euo pipefail

# Follow symlinks. CONTRIBUTING.md installs this file as
# .git/hooks/pre-push -> ../../scripts/check-secrets.sh
# The parent of that hook path is .git, not the worktree.
resolve_path() {
  local path="$1"
  local target dir
  while [[ -L "$path" ]]; do
    target="$(readlink "$path")"
    if [[ "$target" == /* ]]; then
      path="$target"
    else
      dir="$(cd "$(dirname "$path")" && pwd)"
      path="$dir/$target"
    fi
  done
  dir="$(cd "$(dirname "$path")" && pwd)"
  printf '%s\n' "$dir/$(basename "$path")"
}

script_path="$(resolve_path "${BASH_SOURCE[0]}")"
root="$(cd "$(dirname "$script_path")/.." && pwd)"

# A copied hook is not a symlink, so it still lives under .git/hooks.
# Git runs hooks with the worktree as the current directory.
if [[ "$(basename "$root")" == ".git" ]]; then
  if worktree="$(git rev-parse --show-toplevel 2>/dev/null)"; then
    root="$worktree"
  else
    root="$(cd "$root/.." && pwd)"
  fi
fi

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
