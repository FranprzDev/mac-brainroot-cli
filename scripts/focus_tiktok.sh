#!/usr/bin/env bash
set -euo pipefail

TIKTOK_URL="https://www.tiktok.com/foryou"
MODE="${1:---open}"
BOUNDS=""

usage() {
  cat <<USAGE
Uso:
  $0 --open   # abre TikTok (default)
  $0 --focus  # solo enfoca el navegador por defecto
  $0 --open --bounds "x,y,w,h"
USAGE
}

shift || true
while [[ $# -gt 0 ]]; do
  case "$1" in
    --bounds)
      BOUNDS="${2:-}"
      shift 2
      ;;
    *)
      usage
      exit 1
      ;;
  esac
done

if [[ "$MODE" != "--open" && "$MODE" != "--focus" ]]; then
    usage
    exit 1
fi

maximize_default_browser_macos() {
  local browser_id
  browser_id="$(osascript -e 'id of application (path to default web browser)' 2>/dev/null || true)"
  [[ -z "$browser_id" ]] && return 0

  osascript - "$browser_id" "$BOUNDS" <<'APPLESCRIPT' >/dev/null 2>&1 || true
on run argv
  set browserId to item 1 of argv
  set rawBounds to item 2 of argv
  tell application id browserId to activate
  delay 0.2

  set hasCustomBounds to false
  if rawBounds is not "" then
    set oldTids to AppleScript's text item delimiters
    set AppleScript's text item delimiters to ","
    set parts to text items of rawBounds
    set AppleScript's text item delimiters to oldTids
    if (count of parts) is 4 then
      set x1 to (item 1 of parts) as integer
      set y1 to (item 2 of parts) as integer
      set w to (item 3 of parts) as integer
      set h to (item 4 of parts) as integer
      set x2 to x1 + w
      set y2 to y1 + h
      set hasCustomBounds to true
    end if
  end if

  -- Chrome responds better when we set bounds through its own AppleScript dictionary.
  if hasCustomBounds then
    try
      if browserId is "com.google.Chrome" then
        tell application "Google Chrome"
          if (count of windows) > 0 then
            set bounds of front window to {x1, y1, x2, y2}
          end if
        end tell
      end if
    end try
  end if

  tell application "System Events"
    set appName to name of application id browserId
    tell process appName
      if (count of windows) > 0 then
        set frontmost to true
        try
          set value of attribute "AXFullScreen" of front window to false
          delay 0.1
        end try
        try
          set value of attribute "AXZoomed" of front window to false
        end try
        if rawBounds is "" then
          set screenBounds to bounds of window of desktop
          set x1 to item 1 of screenBounds
          set y1 to item 2 of screenBounds
          set x2 to item 3 of screenBounds
          set y2 to item 4 of screenBounds
        end if
        try
          set position of front window to {x1, y1}
        end try
        try
          set size of front window to {x2 - x1, y2 - y1}
        end try
      end if
    end tell
  end tell
end run
APPLESCRIPT
}

enable_tiktok_audio_macos() {
  local browser_id
  browser_id="$(osascript -e 'id of application (path to default web browser)' 2>/dev/null || true)"
  [[ -z "$browser_id" ]] && return 0

  osascript - "$browser_id" <<'APPLESCRIPT' >/dev/null 2>&1 || true
on run argv
  set browserId to item 1 of argv

  -- Ensure system output is not muted and has an audible level.
  set volume output muted false
  if (output volume of (get volume settings)) < 35 then
    set volume output volume 60
  end if

  tell application id browserId to activate
  delay 0.20
  tell application "System Events"
    -- TikTok Web mute/unmute toggle.
    keystroke "m"
  end tell
end run
APPLESCRIPT
}

open_macos() {
  if command -v open >/dev/null 2>&1; then
    local browser_id
    browser_id="$(osascript -e 'id of application (path to default web browser)' 2>/dev/null || true)"

    # Chrome can jump to other Spaces if we use `open URL`.
    # For Chrome, force the front window/tab in the current Space via AppleScript.
    if [[ "$browser_id" == "com.google.Chrome" ]]; then
      osascript - "$MODE" "$TIKTOK_URL" <<'APPLESCRIPT' >/dev/null 2>&1 || true
on run argv
  set runMode to item 1 of argv
  set tiktokUrl to item 2 of argv
  tell application "Google Chrome"
    activate
    if (count of windows) is 0 then
      make new window
    end if
    if runMode is "--open" then
      set URL of active tab of front window to tiktokUrl
    end if
  end tell
end run
APPLESCRIPT

      maximize_default_browser_macos
      if [[ "$MODE" == "--open" ]]; then
        sleep 0.20
        maximize_default_browser_macos
        sleep 0.20
        maximize_default_browser_macos
        enable_tiktok_audio_macos
      fi
      return 0
    fi

    if [[ "$MODE" == "--open" ]]; then
      open "$TIKTOK_URL"
      # Some browsers need a short settle + retry to reliably exit fullscreen
      # before bounds take effect.
      maximize_default_browser_macos
      sleep 0.20
      maximize_default_browser_macos
      sleep 0.20
      maximize_default_browser_macos
      enable_tiktok_audio_macos
      return 0
    fi

    # Enfoca navegador por defecto sin abrir más tabs.
    if [[ -n "$browser_id" ]]; then
      osascript -e "tell application id \"$browser_id\" to activate" >/dev/null 2>&1 || true
    fi
    maximize_default_browser_macos
    return 0
  fi
  return 1
}

open_linux() {
  if command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$TIKTOK_URL" >/dev/null 2>&1 &
    return 0
  fi
  return 1
}

open_windows() {
  if command -v cmd.exe >/dev/null 2>&1; then
    cmd.exe /c start "" "$TIKTOK_URL" >/dev/null 2>&1
    return 0
  fi
  if command -v powershell.exe >/dev/null 2>&1; then
    powershell.exe -NoProfile -Command "Start-Process '$TIKTOK_URL'" >/dev/null 2>&1
    return 0
  fi
  return 1
}

OS_NAME="$(uname -s 2>/dev/null || echo unknown)"
case "$OS_NAME" in
  Darwin)
    open_macos || { echo "No se pudo abrir TikTok en macOS" >&2; exit 1; }
    ;;
  Linux)
    # Linux nativo o WSL
    open_windows || open_linux || { echo "No se pudo abrir TikTok en Linux/WSL" >&2; exit 1; }
    ;;
  MINGW*|MSYS*|CYGWIN*)
    open_windows || { echo "No se pudo abrir TikTok en Windows" >&2; exit 1; }
    ;;
  *)
    # Fallback best effort
    open_macos || open_linux || open_windows || { echo "SO no soportado: $OS_NAME" >&2; exit 1; }
    ;;
esac
