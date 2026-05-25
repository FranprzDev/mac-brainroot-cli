#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ $# -eq 0 ]]; then
  echo "Uso: $0 '<comando de prompt>'"
  echo "Ejemplo: $0 'codex \"implementa test para auth\"'"
  exit 1
fi

PROMPT_CMD="$*"

# Ejecuta primero tu comando de prompt/coding.
eval "$PROMPT_CMD"

# Al terminar, enfoca TikTok automáticamente.
"$SCRIPT_DIR/focus_tiktok.sh"
