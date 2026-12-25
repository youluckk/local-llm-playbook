#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 (3.10+) is required." >&2
  exit 1
fi

if [[ $# -eq 0 ]]; then
  exec python3 "$ROOT/playbook.py" dashboard --open
else
  exec python3 "$ROOT/playbook.py" "$@"
fi
