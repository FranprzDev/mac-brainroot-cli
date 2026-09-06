# mac-brainroot-cli

macOS companion for vibe-coding sessions: one command sets up a 3-panel workspace — TikTok for focus, your terminal agent, and a camera preview with gesture scroll.

## Layout

- 🟩 Left (large): TikTok
- 🟦 Top right: your terminal (`codex` or `claude`)
- 🟨 Bottom right: camera preview with hand-gesture scroll (MediaPipe + OpenCV)

## Use

```bash
tiktok-now --codex
tiktok-now --claude
```

That applies the window layout, opens TikTok, keeps your invoking terminal in place, and starts the camera daemon with gestures.

Helpers live in `scripts/`: focus daemons, AppleScript window tiling, gesture scroll, and `setup_vibe_workspace.sh` for first-time setup.

## Requirements

- macOS
- Python 3.10+
- A terminal agent (`codex` or `claude`)

```bash
pip install -r requirements.txt
```

## How it works

`scripts/tiktok_now.py` orchestrates everything: AppleScript moves windows into the 3-panel grid, `focus_daemon.py` keeps TikTok focused while the agent works, and `gesture_scroll.py` maps hand gestures to scrolling so you never touch the mouse.

Session logs go to `logs/`. The vibe-coding PRD is in `prd-vibe-coding.md`.
