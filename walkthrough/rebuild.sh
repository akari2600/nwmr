#!/usr/bin/env bash
set -euo pipefail

# Rebuild the walkthrough from the versioned Blender master or an explicit file.
#   ./walkthrough/rebuild.sh
#   ./walkthrough/rebuild.sh "exports/Northwest Mall.blend"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Locate Blender
if [[ -n "${BLENDER:-}" ]]; then
  BLENDER_BIN="$BLENDER"
elif command -v blender >/dev/null 2>&1; then
  BLENDER_BIN="$(command -v blender)"
elif [[ -x "/Applications/Blender.app/Contents/MacOS/Blender" ]]; then
  BLENDER_BIN="/Applications/Blender.app/Contents/MacOS/Blender"
else
  echo "Error: Blender executable not found. Install Blender or add it to PATH." >&2
  exit 1
fi

# Ensure Node/npm is on PATH (supports Homebrew & nvm)
if ! command -v npm >/dev/null 2>&1; then
  export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
  if [[ -d "$HOME/.nvm/versions/node" ]]; then
    LATEST_NODE="$(ls "$HOME/.nvm/versions/node" | sort -V | tail -n 1)"
    export PATH="$HOME/.nvm/versions/node/$LATEST_NODE/bin:$PATH"
  fi
fi

echo "============================================================"
echo "  Northwest Mall Walkthrough — Rebuild from Blender Model"
echo "============================================================"

echo ""
echo "[1/3] Exporting GLB via Blender..."
SOURCE="${1:-model/Northwest Mall.blend}"
echo "Source model: $SOURCE"
"$BLENDER_BIN" --background --factory-startup --disable-autoexec --python-exit-code 1 \
  --python "$SCRIPT_DIR/scripts/export_glb.py" -- --blend "$SOURCE"
if [[ "${EXPORT_ONLY:-0}" == 1 ]]; then
  exit 0
fi

# Copy music file if updated in project root
if [[ -f "$ROOT_DIR/disciples-loop.mp3" ]]; then
  mkdir -p "$SCRIPT_DIR/public/audio"
  if [[ ! -f "$SCRIPT_DIR/public/audio/disciples-loop.mp3" ]] || [[ "$ROOT_DIR/disciples-loop.mp3" -nt "$SCRIPT_DIR/public/audio/disciples-loop.mp3" ]]; then
    echo ""
    echo "[2/3] Syncing updated audio loop..."
    cp "$ROOT_DIR/disciples-loop.mp3" "$SCRIPT_DIR/public/audio/disciples-loop.mp3"
  else
    echo ""
    echo "[2/3] Audio loop already up to date."
  fi
else
  echo ""
  echo "[2/3] Skipping audio sync (disciples-loop.mp3 not in root)."
fi

echo ""
echo "[3/3] Typechecking & building web bundle..."
cd "$SCRIPT_DIR"
if [[ ! -d node_modules ]]; then
  npm ci
fi
npm run build

echo ""
echo "Done! Model manifest:"
cat "$SCRIPT_DIR/public/models/model-manifest.json"
echo ""
echo "If 'npm run dev' is running, simply refresh http://localhost:5173/ to see the latest model."
