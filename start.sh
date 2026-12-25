#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Error: python3 (3.10+) is required." >&2
  exit 1
fi

if [[ $# -eq 0 ]]; then
  # Over SSH (or headless Linux), skip --open and let playbook.py auto-bind 0.0.0.0 for LAN/Tailscale access
  if [[ -n "${SSH_CONNECTION:-}${SSH_CLIENT:-}${SSH_TTY:-}" ]]; then
    exec python3 "$ROOT/playbook.py" dashboard
  else
    exec python3 "$ROOT/playbook.py" dashboard --open
  fi
else
  exec python3 "$ROOT/playbook.py" "$@"
fi
