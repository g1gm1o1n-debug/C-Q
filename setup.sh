#!/usr/bin/env bash
# C and Q: setup for macOS / Linux
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 || command -v python || true)
[ -z "$PY" ] && { echo "Python 3.10+ not found"; exit 1; }
"$PY" -c 'import sys; sys.exit(sys.version_info<(3,10))' || { echo "Need Python 3.10+"; exit 1; }
"$PY" -m pip install --disable-pip-version-check -q -r requirements.txt || "$PY" -m pip install --user -q -r requirements.txt
"$PY" bridge.py configure || true
"$PY" bridge.py install
command -v llama-server >/dev/null || echo "WARNING: llama-server not found (brew install llama.cpp)"
echo "Next: ./start-llama.sh, then ./start-room.sh. Settings: config.txt"
