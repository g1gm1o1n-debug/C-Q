# ===================== C and Q settings =====================
# setup.sh copies this file to config.sh. Edit config.sh, not this one.
# Full path to the GGUF model (first part if split).
MODEL="$HOME/models/qwen4/UD-IQ3_XXS/Qwen4-35B-A3B-UD-IQ3_XXS-00001-of-00002.gguf"
# MoE layers kept in RAM. 8 GB VRAM: 28 | 12 GB: 18 | 16 GB: 10 | 24 GB+: 0 (Apple Silicon: 0)
N_CPU_MOE=28
CTX=16384
THREADS=""
LLAMA_PORT=8080
ROOM_PORT=8765
EXTRA=""
