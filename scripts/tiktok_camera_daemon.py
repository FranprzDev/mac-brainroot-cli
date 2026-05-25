#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import signal
import subprocess
import sys
import time
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="External TikTok camera daemon")
    parser.add_argument("--bounds", default="")
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--open-once", action="store_true")
    parser.add_argument("--gestures", action="store_true")
    parser.add_argument("--gesture-debug", action="store_true")
    parser.add_argument("--gesture-diagnose", action="store_true")
    parser.add_argument("--list-cameras", action="store_true")
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--no-camera-preview", action="store_true")
    parser.add_argument("--camera-index", type=int, default=-1)
    parser.add_argument("--max-camera-index", type=int, default=6)
    parser.add_argument("--cooldown", type=float, default=1.2)
    parser.add_argument("--fist-move-threshold", type=float, default=0.02)
    parser.add_argument("--open-palm-fingers", type=int, default=4)
    parser.add_argument("--preview-bounds", default="")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    script_dir = Path(__file__).resolve().parent
    focus_script = script_dir / "focus_tiktok.sh"
    gesture_script = script_dir / "gesture_scroll.py"
    logs_dir = script_dir.parent / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / "gesture.log"

    def log(msg: str) -> None:
        line = f"[{dt.datetime.now().isoformat(timespec='seconds')}] {msg}"
        print(line, file=sys.stderr)
        with log_path.open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    if args.list_cameras:
        gcmd = [
            sys.executable,
            str(gesture_script),
            "--list-cameras",
            "--max-camera-index",
            str(args.max_camera_index),
        ]
        if args.gesture_diagnose:
            gcmd.append("--diagnose")
        if args.preview_only:
            gcmd.append("--preview-only")
        log(f"list-cameras cmd: {' '.join(gcmd)}")
        return subprocess.run(gcmd).returncode

    # Open once on startup.
    open_cmd = [str(focus_script), "--open"]
    if args.bounds:
        open_cmd.extend(["--bounds", args.bounds])
    open_res = subprocess.run(open_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if open_res.returncode != 0:
        log("Failed to open/focus TikTok window.")
        if open_res.stderr:
            log(f"focus stderr: {open_res.stderr.strip()}")

    gesture_proc: subprocess.Popen[str] | None = None
    if args.gestures:
        gcmd = [
            sys.executable,
            str(gesture_script),
            "--camera-index",
            str(args.camera_index),
            "--max-camera-index",
            str(args.max_camera_index),
            "--cooldown",
            str(args.cooldown),
            "--fist-move-threshold",
            str(args.fist_move_threshold),
            "--open-palm-fingers",
            str(args.open_palm_fingers),
        ]
        if args.gesture_debug:
            gcmd.append("--debug")
        if args.gesture_diagnose:
            gcmd.append("--diagnose")
        if args.preview_only:
            gcmd.append("--preview-only")
        if args.no_camera_preview:
            gcmd.append("--no-preview")
        if args.preview_bounds:
            gcmd.extend(["--preview-bounds", args.preview_bounds])
        log(
            "[daemon] starting gesture worker "
            f"(camera_index={args.camera_index}, max_index={args.max_camera_index}, "
            f"debug={args.gesture_debug}, diagnose={args.gesture_diagnose}, preview_only={args.preview_only})"
        )
        log(f"gesture cmd: {' '.join(gcmd)}")
        gesture_proc = subprocess.Popen(gcmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    keep_running = True

    def _stop(_sig: int, _frame: object) -> None:
        nonlocal keep_running
        keep_running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    try:
        while keep_running:
            if gesture_proc is not None and gesture_proc.poll() is not None:
                out, err = gesture_proc.communicate()
                log(f"[daemon] gesture worker exited early with code {gesture_proc.returncode}")
                if out.strip():
                    log(f"gesture stdout: {out.strip()}")
                if err.strip():
                    log(f"gesture stderr: {err.strip()}")
                return gesture_proc.returncode or 1
            fcmd = [str(focus_script), "--focus"]
            if args.bounds:
                fcmd.extend(["--bounds", args.bounds])
            subprocess.run(fcmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(args.interval)
    finally:
        if gesture_proc and gesture_proc.poll() is None:
            gesture_proc.terminate()
            try:
                gesture_proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                gesture_proc.kill()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
