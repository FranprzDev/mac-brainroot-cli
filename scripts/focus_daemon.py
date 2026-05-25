#!/usr/bin/env python3
from __future__ import annotations

import argparse
import subprocess
import threading
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Keep TikTok browser focused")
    parser.add_argument("--bounds", default="")
    parser.add_argument("--interval", type=float, default=2.0)
    parser.add_argument("--open-once", action="store_true")
    return parser.parse_args()


def run_focus(focus_script: Path, mode: str, bounds: str) -> None:
    cmd = [str(focus_script), mode]
    if bounds:
        cmd.extend(["--bounds", bounds])
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> int:
    args = parse_args()
    script_dir = Path(__file__).resolve().parent
    focus_script = script_dir / "focus_tiktok.sh"

    if args.open_once:
        run_focus(focus_script, "--open", args.bounds)

    stop_event = threading.Event()
    try:
        while not stop_event.is_set():
            run_focus(focus_script, "--focus", args.bounds)
            stop_event.wait(args.interval)
    except KeyboardInterrupt:
        pass

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
