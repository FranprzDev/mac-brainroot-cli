#!/usr/bin/env python3
"""Gesture-based TikTok scrolling worker.

Hand gestures:
- Open palm (N fingers up) => PageUp
- Closed fist + downward movement => PageDown
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from dataclasses import dataclass

try:
    import cv2  # type: ignore
    from pynput.keyboard import Controller, Key  # type: ignore
except Exception as exc:  # pragma: no cover
    print(
        "Missing dependencies. Install with: pip install opencv-python mediapipe pynput",
        file=sys.stderr,
    )
    print(f"Import error: {exc}", file=sys.stderr)
    sys.exit(2)


def load_hands_cls():
    try:
        import mediapipe as mp  # type: ignore
    except Exception as exc:
        raise RuntimeError(f"Could not import mediapipe: {exc}") from exc

    try:
        return mp.solutions.hands.Hands
    except Exception:
        pass

    try:
        from mediapipe.python.solutions.hands import Hands  # type: ignore
        return Hands
    except Exception:
        pass

    raise RuntimeError("Could not load MediaPipe Hands API from this installation.")


def load_mediapipe_module():
    try:
        import mediapipe as mp  # type: ignore
        return mp
    except Exception:
        return None


def load_drawing_helpers():
    try:
        import mediapipe as mp  # type: ignore
        return mp.solutions.drawing_utils, mp.solutions.hands.HAND_CONNECTIONS
    except Exception:
        pass

    try:
        from mediapipe.python.solutions import drawing_utils  # type: ignore
        from mediapipe.python.solutions.hands import HAND_CONNECTIONS  # type: ignore
        return drawing_utils, HAND_CONNECTIONS
    except Exception:
        return None, None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Hand-gesture scroll worker")
    parser.add_argument("--camera-index", type=int, default=-1, help="-1 = auto-detect")
    parser.add_argument("--max-camera-index", type=int, default=6, help="used when --camera-index=-1")
    parser.add_argument("--cooldown", type=float, default=0.9)
    parser.add_argument("--min-hold-seconds", type=float, default=0.5, help="minimum time gesture must be stable")
    parser.add_argument("--fist-move-threshold", type=float, default=0.015, help="normalized wrist Y delta")
    parser.add_argument("--open-palm-fingers", type=int, default=3, help="fingers-up threshold for scroll up")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--diagnose", action="store_true", help="print detailed camera/backend diagnostics")
    parser.add_argument("--list-cameras", action="store_true", help="list usable cameras and exit")
    parser.add_argument("--preview-only", action="store_true", help="show camera preview without gesture detection")
    parser.add_argument("--no-preview", action="store_true")
    parser.add_argument("--preview-bounds", type=str, default="", help="x,y,w,h")
    return parser.parse_args()


@dataclass
class CameraCandidate:
    index: int
    backend_name: str
    backend_flag: int | None


def _backend_candidates(index: int) -> list[CameraCandidate]:
    candidates: list[CameraCandidate] = []
    if sys.platform == "darwin":
        candidates.append(CameraCandidate(index, "CAP_AVFOUNDATION", cv2.CAP_AVFOUNDATION))
    candidates.append(CameraCandidate(index, "CAP_ANY", None))
    return candidates


def _open_candidate(candidate: CameraCandidate) -> cv2.VideoCapture:
    if candidate.backend_flag is None:
        return cv2.VideoCapture(candidate.index)
    return cv2.VideoCapture(candidate.index, candidate.backend_flag)


def _probe_camera(candidate: CameraCandidate, diagnose: bool = False) -> tuple[bool, cv2.VideoCapture]:
    cap = _open_candidate(candidate)
    if not cap.isOpened():
        if diagnose:
            print(
                f"[camera] index={candidate.index} backend={candidate.backend_name} opened=false",
                file=sys.stderr,
            )
        cap.release()
        return False, cap
    ok, _ = cap.read()
    if diagnose:
        print(
            f"[camera] index={candidate.index} backend={candidate.backend_name} opened=true read_ok={ok}",
            file=sys.stderr,
        )
    if not ok:
        cap.release()
        return False, cap
    return True, cap


def open_camera(index: int, diagnose: bool = False) -> tuple[cv2.VideoCapture | None, str | None]:
    for candidate in _backend_candidates(index):
        ok, cap = _probe_camera(candidate, diagnose=diagnose)
        if ok:
            return cap, candidate.backend_name
    return None, None


def pick_camera(max_index: int, diagnose: bool = False) -> tuple[int, cv2.VideoCapture, str] | tuple[None, None, None]:
    for idx in range(0, max_index + 1):
        cap, backend_name = open_camera(idx, diagnose=diagnose)
        if cap is not None and backend_name is not None:
            return idx, cap, backend_name
    return None, None, None


def list_cameras(max_index: int) -> int:
    print(f"Scanning camera indexes 0..{max_index}", file=sys.stderr)
    found = False
    for idx in range(0, max_index + 1):
        for candidate in _backend_candidates(idx):
            ok, cap = _probe_camera(candidate, diagnose=True)
            if ok:
                found = True
                print(f"usable_camera index={idx} backend={candidate.backend_name}")
                cap.release()
                break
    if not found:
        print("No usable camera found.", file=sys.stderr)
        return 2
    return 0


def _finger_count(landmarks) -> int:
    fingers = 0
    tip_pip_pairs = [(8, 6), (12, 10), (16, 14), (20, 18)]
    for tip, pip in tip_pip_pairs:
        if landmarks[tip].y < landmarks[pip].y:
            fingers += 1
    return fingers


def _send_scroll_action(direction: str, keyboard: Controller) -> None:
    # On macOS, send keys explicitly to Chrome so gestures never type into Codex/terminal.
    if sys.platform == "darwin":
        keycode = "116" if direction == "up" else "121"  # 116=PageUp, 121=PageDown
        script = f'''
tell application "Google Chrome" to activate
delay 0.03
tell application "System Events"
  key code {keycode}
end tell
'''
        subprocess.run(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return

    if direction == "up":
        keyboard.press(Key.page_up)
        keyboard.release(Key.page_up)
    else:
        keyboard.press(Key.page_down)
        keyboard.release(Key.page_down)


def main() -> int:
    args = parse_args()
    preview_name = "gesture-scroll"

    if args.list_cameras:
        return list_cameras(args.max_camera_index)

    if args.camera_index >= 0:
        cap, backend_name = open_camera(args.camera_index, diagnose=args.diagnose)
        if cap is None:
            print(
                f"Could not open camera index {args.camera_index}. Try --diagnose or --list-cameras.",
                file=sys.stderr,
            )
            return 2
        print(f"[camera] using index={args.camera_index} backend={backend_name}", file=sys.stderr)
    else:
        picked_idx, cap, backend_name = pick_camera(args.max_camera_index, diagnose=args.diagnose)
        if cap is None:
            print(
                (
                    f"Could not auto-detect any camera in range 0..{args.max_camera_index}. "
                    "Run with --diagnose or --list-cameras."
                ),
                file=sys.stderr,
            )
            return 2
        print(f"[camera] using auto-detected index={picked_idx} backend={backend_name}", file=sys.stderr)

    preview_rect: tuple[int, int, int, int] | None = None
    if args.preview_bounds:
        try:
            x_s, y_s, w_s, h_s = args.preview_bounds.split(",")
            preview_rect = (int(x_s), int(y_s), int(w_s), int(h_s))
        except Exception:
            preview_rect = None

    if args.debug or not args.no_preview:
        cv2.namedWindow(preview_name, cv2.WINDOW_NORMAL)
        if preview_rect:
            x, y, w, h = preview_rect
            cv2.resizeWindow(preview_name, w, h)
            cv2.moveWindow(preview_name, x, y)

    if args.preview_only:
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    time.sleep(0.02)
                    continue
                if args.debug or not args.no_preview:
                    if preview_rect:
                        x, y, w, h = preview_rect
                        cv2.resizeWindow(preview_name, w, h)
                        cv2.moveWindow(preview_name, x, y)
                    cv2.imshow(preview_name, frame)
                    if cv2.waitKey(1) & 0xFF == 27:
                        break
        except KeyboardInterrupt:
            pass
        finally:
            cap.release()
            if args.debug or not args.no_preview:
                cv2.destroyAllWindows()
        return 0

    try:
        hands_cls = load_hands_cls()
    except Exception as exc:
        print(str(exc), file=sys.stderr)
        print("Tip: run `uv sync` and verify mediapipe is installed correctly.", file=sys.stderr)
        cap.release()
        return 2

    keyboard = Controller()
    mp_mod = load_mediapipe_module()
    drawing_utils, hand_connections = load_drawing_helpers()

    hands = hands_cls(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.35,
        min_tracking_confidence=0.35,
    )

    last_trigger = 0.0
    last_wrist_y: float | None = None
    open_palm_since: float | None = None
    fist_since: float | None = None

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                time.sleep(0.02)
                continue

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            status = "NO_HAND"
            if results.multi_hand_landmarks:
                hand = results.multi_hand_landmarks[0]
                lm = hand.landmark
                wrist_y = lm[0].y
                fingers_up = _finger_count(lm)
                now = time.time()
                action = "none"
                status = "HAND"

                if fingers_up >= args.open_palm_fingers:
                    if open_palm_since is None:
                        open_palm_since = now
                    if now - open_palm_since >= args.min_hold_seconds and now - last_trigger >= args.cooldown:
                        _send_scroll_action("up", keyboard)
                        last_trigger = now
                        action = "scroll_up"
                else:
                    open_palm_since = None

                if last_wrist_y is not None:
                    wrist_delta = wrist_y - last_wrist_y
                    if fingers_up <= 1:
                        if fist_since is None:
                            fist_since = now
                        if (
                            now - fist_since >= args.min_hold_seconds
                            and wrist_delta > args.fist_move_threshold
                            and now - last_trigger >= args.cooldown
                        ):
                            _send_scroll_action("down", keyboard)
                            last_trigger = now
                            action = "scroll_down"
                    else:
                        fist_since = None
                last_wrist_y = wrist_y

                if args.debug and drawing_utils is not None and hand_connections is not None:
                    drawing_utils.draw_landmarks(frame, hand, hand_connections)
                if args.debug:
                    cv2.putText(
                        frame,
                        f"{status} fingers={fingers_up} wrist_y={wrist_y:.3f} action={action}",
                        (20, 35),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 255, 0),
                        2,
                    )
            else:
                last_wrist_y = None
                if args.debug:
                    cv2.putText(
                        frame,
                        "NO_HAND",
                        (20, 35),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 0, 255),
                        2,
                    )

            if args.debug or not args.no_preview:
                if preview_rect:
                    x, y, w, h = preview_rect
                    cv2.resizeWindow(preview_name, w, h)
                    cv2.moveWindow(preview_name, x, y)
                cv2.imshow(preview_name, frame)
                if cv2.waitKey(1) & 0xFF == 27:
                    break

    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        hands.close()
        if args.debug or not args.no_preview:
            cv2.destroyAllWindows()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
