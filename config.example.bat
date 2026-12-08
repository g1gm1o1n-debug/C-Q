@echo off
rem ===================== C and Q settings =====================
rem setup.bat copies this file to config.bat. Edit config.bat, not this one.

rem Full path to the GGUF model. If the model is split into parts, give the first file (...-00001-of-0000N.gguf).
set "MODEL=C:\models\qwen4\UD-IQ3_XXS\Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf"

rem MoE layers kept in system RAM instead of VRAM. More = less VRAM, a bit slower.
rem Rough start for Qwen4-35B-A3B: 8 GB VRAM: 28 | 12 GB: 18 | 16 GB: 10 | 24 GB+: 0
rem Out-of-memory error at start: increase it. Lots of free VRAM: decrease it.
set "N_CPU_MOE=28"

rem Context (tokens). 16384 leaves room for plugins, memory and project files. Out of VRAM: 8192.
set "CTX=16384"

rem CPU threads (empty = half of logical cores).
set "THREADS="

set "LLAMA_PORT=8080"
set "ROOM_PORT=8765"

rem Extra llama-server flags, if you need them.
set "EXTRA="
