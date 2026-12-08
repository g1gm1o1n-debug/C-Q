#!/usr/bin/env bash
cd "$(dirname "$0")"
[ "$1" = "--quiet" ] || export ROOM_OPEN=1
exec "$(command -v python3 || command -v python)" bridge.py web
