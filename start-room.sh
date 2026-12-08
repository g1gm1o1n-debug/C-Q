#!/usr/bin/env bash
cd "$(dirname "$0")"
[ -f config.sh ] && . ./config.sh
export LLAMA_URL="http://127.0.0.1:${LLAMA_PORT:-8080}" ROOM_PORT="${ROOM_PORT:-8765}"
[ "$1" = "--quiet" ] || export ROOM_OPEN=1
PY=$(command -v python3 || command -v python)
exec "$PY" bridge.py web
