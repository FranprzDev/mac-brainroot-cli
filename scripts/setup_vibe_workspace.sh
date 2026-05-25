#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# 1) Abre 4 ventanas de iTerm2 en el proyecto.
osascript <<APPLESCRIPT
 tell application "iTerm"
     activate
     repeat with i from 1 to 4
         create window with default profile
         tell current session of current window
             write text "cd '$PROJECT_DIR'"
         end tell
     end repeat
 end tell
APPLESCRIPT

# 2) Deja TikTok listo al frente (podés correr este comando en otro momento también).
"$SCRIPT_DIR/focus_tiktok.sh"

echo "Workspace listo: 4 terminales + TikTok activo."
