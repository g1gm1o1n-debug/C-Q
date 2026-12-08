#!/usr/bin/env bash
cd "$(dirname "$0")"
[ -f config.sh ] || { echo "Run ./setup.sh first"; exit 1; }
. ./config.sh
[ -f "$MODEL" ] || { echo "Model not found: $MODEL (set MODEL in config.sh)"; exit 1; }
command -v llama-server >/dev/null || { echo "llama-server not found (brew install llama.cpp)"; exit 1; }
T=${THREADS:-$(( $(getconf _NPROCESSORS_ONLN) / 2 ))}
exec llama-server -m "$MODEL" -ngl 99 --n-cpu-moe "${N_CPU_MOE:-0}" -np 1 -c "${CTX:-16384}" -fa on -ctk q8_0 -ctv q8_0 \
  -t "$T" --jinja --port "${LLAMA_PORT:-8080}" $EXTRA
