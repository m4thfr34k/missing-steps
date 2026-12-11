#!/usr/bin/env bash
# Copy _template/ into builds/NNN-slug.
# Usage: scripts/new-build.sh 001-short-name

set -euo pipefail

usage() {
  cat <<'EOF'
Usage: scripts/new-build.sh NNN-slug

Copy _template/ to builds/NNN-slug. The name is three digits, a hyphen, then
a short lowercase slug.

Example:
  scripts/new-build.sh 001-short-name

Replace every TODO from a real run before you commit the folder.
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

if [[ $# -ne 1 ]]; then
  usage >&2
  exit 1
fi

slug="$1"

if [[ ! "$slug" =~ ^[0-9]{3}-[a-z0-9]+(-[a-z0-9]+)*$ ]]; then
  echo "Name must look like 001-short-name: three digits, then lowercase words separated by hyphens." >&2
  exit 1
fi

if ((${#slug} > 60)); then
  echo "Name is too long (${#slug} characters). Keep it under 60." >&2
  exit 1
fi

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="$root/builds/$slug"
template="$root/_template"

if [[ ! -d "$template" ]]; then
  echo "Missing template directory: $template" >&2
  exit 1
fi

if [[ -e "$dest" || -L "$dest" ]]; then
  echo "Already exists: $dest" >&2
  exit 1
fi

mkdir -p "$root/builds"
cp -a "$template" "$dest"

number="${slug%%-*}"
readme="$dest/README.md"
tmp="$(mktemp)"
awk -v n="$number" 'NR == 1 { sub(/^# NNN\./, "# " n ".") } { print }' "$readme" >"$tmp"
mv "$tmp" "$readme"

cat <<EOF
Created builds/$slug

Next:
  1. Replace every TODO from the run you actually did.
  2. Add a row to the index in README.md when the write-up is real.
  3. Run scripts/check-secrets.sh before you commit.
EOF
