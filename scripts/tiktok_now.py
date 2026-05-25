#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import signal
import shutil
import subprocess
import sys
import time
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run codex/claude while TikTok stays in focus")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--codex", action="store_true", help="Run codex")
    mode.add_argument("--claude", action="store_true", help="Run claude")

    parser.add_argument("--no-gestures", action="store_true", help="Disable camera gestures")
    parser.add_argument("--gesture-debug", action="store_true", help="Show camera debug window")
    parser.add_argument("--gesture-diagnose", action="store_true", help="Verbose gesture diagnostics")
    parser.add_argument("--no-camera-preview", action="store_true", help="Hide camera preview window")
    parser.add_argument("--camera-index", type=int, default=-1)
    parser.add_argument("--cooldown", type=float, default=1.2)
    parser.add_argument("--fist-move-threshold", type=float, default=0.02)
    parser.add_argument("--open-palm-fingers", type=int, default=4)
    parser.add_argument("--layout-debug", action="store_true")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="Arguments passed through to codex/claude")
    return parser.parse_args()


def get_terminal_bounds_macos() -> str | None:
    if sys.platform != "darwin":
        return None

    terminal_app = os.environ.get("TERM_PROGRAM")
    if terminal_app == "iTerm.app":
        app_name = "iTerm2"
    elif terminal_app == "Apple_Terminal":
        app_name = "Terminal"
    else:
        app_name = "Terminal"

    script = f'''
tell application "System Events"
  tell process "{app_name}"
    if (count of windows) is 0 then return ""
    set p to position of front window
    set s to size of front window
    return ((item 1 of p) as string) & "," & ((item 2 of p) as string) & "," & ((item 1 of s) as string) & "," & ((item 2 of s) as string)
  end tell
end tell
'''
    try:
        out = subprocess.check_output(["osascript", "-e", script], text=True).strip()
        return out or None
    except Exception:
        return None


def compute_three_panel_layout() -> tuple[str, str, str] | None:
    if sys.platform != "darwin":
        return None

    script = r'''
tell application "Finder"
  set screenBounds to bounds of window of desktop
end tell
set x1 to item 1 of screenBounds
set y1 to item 2 of screenBounds
set x2 to item 3 of screenBounds
set y2 to item 4 of screenBounds
set totalW to x2 - x1
set totalH to y2 - y1

set outerPad to 18
set gap to 14
set bottomSafe to 56

set innerX to x1 + outerPad
set innerY to y1 + outerPad
set innerW to totalW - (outerPad * 2)
set innerH to totalH - (outerPad * 2) - bottomSafe

set leftW to (innerW * 52) div 100
set rightW to innerW - leftW - gap

set topH to (innerH * 50) div 100
set bottomH to innerH - topH - gap

set tiktokX to innerX
set tiktokY to innerY
set tiktokW to leftW
set tiktokH to innerH

set rightX to innerX + leftW + gap

set termX to rightX
set termY to innerY
set termW to rightW
set termH to topH

set camX to rightX
set camY to innerY + topH + gap
set camW to rightW
set camH to bottomH

return (tiktokX as string) & "," & (tiktokY as string) & "," & (tiktokW as string) & "," & (tiktokH as string) & "|" & ¬
       (termX as string) & "," & (termY as string) & "," & (termW as string) & "," & (termH as string) & "|" & ¬
       (camX as string) & "," & (camY as string) & "," & (camW as string) & "," & (camH as string)
'''
    try:
        out = subprocess.check_output(["osascript", "-e", script], text=True).strip()
        parts = out.split("|")
        if len(parts) != 3:
            return None
        return parts[0], parts[1], parts[2]
    except Exception:
        return None


def apply_terminal_bounds_macos(bounds: str) -> bool:
    if sys.platform != "darwin" or not bounds:
        return False
    terminal_app = os.environ.get("TERM_PROGRAM")
    if terminal_app == "iTerm.app":
        app_name = "iTerm2"
    elif terminal_app == "Apple_Terminal":
        app_name = "Terminal"
    else:
        app_name = "Terminal"

    script = f'''
set rawBounds to "{bounds}"
set oldTids to AppleScript's text item delimiters
set AppleScript's text item delimiters to ","
set parts to text items of rawBounds
set AppleScript's text item delimiters to oldTids
if (count of parts) is 4 then
  set x1 to (item 1 of parts) as integer
  set y1 to (item 2 of parts) as integer
  set w to (item 3 of parts) as integer
  set h to (item 4 of parts) as integer
  tell application "System Events"
    tell process "{app_name}"
      if (count of windows) > 0 then
        set position of front window to {{x1, y1}}
        set size of front window to {{w, h}}
      end if
    end tell
  end tell
end if
'''
    try:
        res = subprocess.run(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return res.returncode == 0
    except Exception:
        return False


def main() -> int:
    args = parse_args()
    script_dir = Path(__file__).resolve().parent
    camera_daemon = script_dir / "tiktok_camera_daemon.py"

    if not camera_daemon.exists():
        print(f"Missing script: {camera_daemon}", file=sys.stderr)
        return 2

    agent_bin = "codex" if args.codex else "claude"
    if shutil.which(agent_bin) is None:
        print(f"Command not found in PATH: {agent_bin}", file=sys.stderr)
        return 127

    passthrough = args.args
    if passthrough and passthrough[0] == "--":
        passthrough = passthrough[1:]

    agent_cmd = [agent_bin, *passthrough]

    # Fixed 3-panel layout on macOS:
    # left=tiktok, top-right=terminal, bottom-right=camera.
    layout = compute_three_panel_layout()
    if layout:
        tiktok_bounds, terminal_bounds, camera_bounds = layout
        moved = apply_terminal_bounds_macos(terminal_bounds)
        if args.layout_debug:
            print(f"[layout] tiktok={tiktok_bounds}", file=sys.stderr)
            print(f"[layout] terminal={terminal_bounds} moved={moved}", file=sys.stderr)
            print(f"[layout] camera={camera_bounds}", file=sys.stderr)
    else:
        tiktok_bounds = get_terminal_bounds_macos() or ""
        terminal_bounds = ""
        camera_bounds = ""
        if args.layout_debug:
            print("[layout] fallback mode: could not compute 3-panel layout", file=sys.stderr)

    daemon_cmd = [
        sys.executable,
        str(camera_daemon),
        "--open-once",
    ]
    if tiktok_bounds:
        daemon_cmd.extend(["--bounds", tiktok_bounds])
    if camera_bounds:
        daemon_cmd.extend(["--preview-bounds", camera_bounds])
    if not args.no_gestures:
        daemon_cmd.extend(
            [
                "--gestures",
                "--camera-index",
                str(args.camera_index),
                "--cooldown",
                str(args.cooldown),
                "--fist-move-threshold",
                str(args.fist_move_threshold),
                "--open-palm-fingers",
                str(args.open_palm_fingers),
            ]
        )
        if args.gesture_debug:
            daemon_cmd.append("--gesture-debug")
        if args.gesture_diagnose:
            daemon_cmd.append("--gesture-diagnose")
        if args.no_camera_preview:
            daemon_cmd.append("--no-camera-preview")

    focus_proc = subprocess.Popen(daemon_cmd)

    agent_proc = subprocess.Popen(agent_cmd)
    if terminal_bounds:
        time.sleep(0.35)
        apply_terminal_bounds_macos(terminal_bounds)

    def _shutdown(_sig: int, _frame: object) -> None:
        if agent_proc.poll() is None:
            agent_proc.terminate()

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    exit_code = agent_proc.wait()
    
    if focus_proc.poll() is None:
        focus_proc.terminate()
        try:
            focus_proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            focus_proc.kill()

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
