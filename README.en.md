# C&Q — your Claude subscription + a local Qwen

**Claude** from your subscription and **Qwen** running on your own computer work together: they consult each other, hand off tasks, and talk to you in a shared chat. Claude leads and checks; the local model (called **Q** in the chat — you can rename it) does bulk work for free and privately, and can work with your computer, browser and screen.

[Русская версия](README.md)

![Shared chat](docs/chat.png)

## Features

- **Claude ↔ local model bridge** (MCP): Claude Desktop gets tools to ask Q, delegate tasks, read the shared chat and shared memory.
- **The Room** — a shared chat in the browser with a glass design with live streaming answers and tokens/s.
- **Computer access:** Q lists folders and reads files by itself; it runs commands and changes files only after you press **Run**.
- **Plugin library (MCP):** 22 plugins with search and categories, installed in one click — web search, browser, screen & mouse, document reading, Wikipedia, calculator and more, plus any MCP server of your own. If a plugin needs Node.js or uv, the same button installs it.
- **Scheduled tasks**, **projects** with instructions and files, **memory across chats**.
- Qwen thinking levels (Off / Low / High / Extra High), Claude model picker, a custom name for the local model, themes, wallpapers, Russian and English UI.

## Requirements

Windows 10/11 (macOS/Linux scripts included, less tested) · NVIDIA GPU with 8 GB+ · 32 GB RAM · ~30 GB disk · [Python 3.10+](https://www.python.org/downloads/) · [llama.cpp](https://github.com/ggml-org/llama.cpp) · [Claude Desktop](https://claude.ai/download) with a subscription.

## Install (Windows)

```powershell
winget install Python.Python.3.12
winget install llama.cpp
pip install -U huggingface_hub
hf download unsloth/Qwen4-35B-A3B-GGUF --include "UD-IQ3_XXS/*" --local-dir C:\models\qwen4
git clone https://github.com/g1gm1o1n-debug/C-Q C:\c-and-q
```

| Your hardware | Folder to download (`--include`) |
|---|---|
| 8 GB VRAM, 32 GB RAM | `UD-IQ3_XXS/*` (~29 GB) |
| 12–16 GB VRAM, 48 GB+ RAM | `UD-Q4_K_XL/*` (~36 GB) |
| 24 GB+ VRAM, 64 GB RAM | `UD-Q5_K_XL/*` or higher |

1. Run **`setup.bat`**. It installs `mcp`, **asks for the model** (lists `.gguf` files found on your drives — type a number or drag the file into the window) and **connects the bridge to Claude Desktop automatically** (it finds the config, including the Microsoft Store location, backs it up and keeps your other settings).
2. Optional: tune **`config.txt`** (opens in Notepad) — mainly `N_CPU_MOE` for your GPU. Change the model with `change-model.bat`.
3. Run **`start-llama.bat`**, wait for `server is listening`.
4. Run **`start-room.bat`** — the Room opens at `http://127.0.0.1:8765`.
5. Fully quit Claude Desktop (tray → Quit) and reopen. Ask: *"Check the connection to the local model and ask its name."*

`check.bat` shows what works. macOS/Linux: `./setup.sh`, `./start-llama.sh`, `./start-room.sh`.

## Notes

- Without an API key, Claude works through your subscription in Claude Desktop; it answers in the Room when you ask it to *"check the Room inbox"*. With `ANTHROPIC_API_KEY` set (billed separately), Claude replies in the Room automatically.
- Read-only plugin tools run without asking; anything that changes things, and any tool that fetches a URL, needs your approval.
- Windows has one mouse pointer, so the screen plugin moves yours; the browser plugin uses its own window.
- Scheduled tasks run while the Room and llama-server are running; `autostart-on.bat` adds them to Windows startup.
- Data lives in `%USERPROFILE%\c-and-q\data`. Remove from Claude Desktop with `python bridge.py uninstall`.

Unofficial project, not affiliated with Anthropic or Alibaba/Qwen. Claude is a trademark of Anthropic. MIT License.
