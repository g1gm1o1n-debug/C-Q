#!/usr/bin/env bash
# C and Q: setup for macOS / Linux
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python || true)
[ -z "$PY" ] && { echo "Python 3.10+ not found"; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info>=(3,10) else 1)' || { echo "Need Python 3.10+"; exit 1; }
"$PY" -m pip install --disable-pip-version-check -q -r requirements.txt || "$PY" -m pip install --user -q -r requirements.txt
[ -f config.sh ] || { cp config.example.sh config.sh; echo "Created config.sh — set MODEL in it."; }
. ./config.sh
LLAMA_URL="http://127.0.0.1:${LLAMA_PORT:-8080}" ROOM_PORT="${ROOM_PORT:-8765}" "$PY" bridge.py install
command -v llama-server >/dev/null || echo "WARNING: llama-server not found (brew install llama.cpp)"
echo "Next: edit config.sh, then ./start-llama.sh and ./start-room.sh"
