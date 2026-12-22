#!/usr/bin/env bash
set -euo pipefail

# Build and deploy the Northwest Mall walkthrough to Cloudflare using the `cf` CLI.
#
# Usage:
#   ./walkthrough/deploy.sh                            # Build web bundle & deploy
#   ./walkthrough/deploy.sh --rebuild                  # Re-export latest .blend, build, & deploy
#   ./walkthrough/deploy.sh --rebuild path/to/file.blend

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# Locate `cf` CLI (searches PATH, Homebrew, and all nvm Node versions)
find_cf() {
  if command -v cf >/dev/null 2>&1; then
    command -v cf
    return 0
  fi
  for dir in /opt/homebrew/bin /usr/local/bin "$HOME"/.nvm/versions/node/*/bin; do
    if [[ -x "$dir/cf" ]]; then
      echo "$dir/cf"
      return 0
    fi
  done
  return 1
}

CF_BIN="$(find_cf || true)"
if [[ -z "$CF_BIN" ]]; then
  echo "Error: Cloudflare CLI ('cf') not found. Install it with: npm install -g cf" >&2
  exit 1
fi
CF_DIR="$(dirname "$CF_BIN")"
export PATH="$CF_DIR:/opt/homebrew/bin:/usr/local/bin:$PATH"

# Ensure npm is on PATH as well
if ! command -v npm >/dev/null 2>&1 && [[ -d "$HOME/.nvm/versions/node" ]]; then
  LATEST_NODE="$(ls "$HOME/.nvm/versions/node" | sort -V | tail -n 1)"
  export PATH="$HOME/.nvm/versions/node/$LATEST_NODE/bin:$PATH"
fi

# Load CFKEY from root .env (or walkthrough/.env) without printing the secret
ENV_FILE=""
if [[ -f "$ROOT_DIR/.env" ]]; then
  ENV_FILE="$ROOT_DIR/.env"
elif [[ -f "$SCRIPT_DIR/.env" ]]; then
  ENV_FILE="$SCRIPT_DIR/.env"
fi

if [[ -z "${CLOUDFLARE_API_TOKEN:-}" ]]; then
  if [[ -n "$ENV_FILE" ]]; then
    RAW_KEY="$(grep -E '^(CFKEY|CLOUDFLARE_API_TOKEN)=' "$ENV_FILE" | head -n 1 | cut -d= -f2- | tr -d '"' | tr -d "'" | tr -d '\r' || true)"
    if [[ -n "$RAW_KEY" ]]; then
      export CLOUDFLARE_API_TOKEN="$RAW_KEY"
    fi
  fi
fi

if [[ -z "${CLOUDFLARE_API_TOKEN:-}" ]]; then
  echo "Error: CFKEY (or CLOUDFLARE_API_TOKEN) not found in .env or environment." >&2
  exit 1
fi

# Auto-resolve CLOUDFLARE_ACCOUNT_ID if not already set
if [[ -z "${CLOUDFLARE_ACCOUNT_ID:-}" ]]; then
  if [[ -n "$ENV_FILE" ]]; then
    RAW_ACC="$(grep -E '^CLOUDFLARE_ACCOUNT_ID=' "$ENV_FILE" | head -n 1 | cut -d= -f2- | tr -d '"' | tr -d "'" | tr -d '\r' || true)"
    if [[ -n "$RAW_ACC" ]]; then
      export CLOUDFLARE_ACCOUNT_ID="$RAW_ACC"
    fi
  fi
fi

if [[ -z "${CLOUDFLARE_ACCOUNT_ID:-}" ]]; then
  CLOUDFLARE_ACCOUNT_ID="$(curl -sS "https://api.cloudflare.com/client/v4/accounts" \
    -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" \
    | python3 -c "import sys,json; d=json.load(sys.stdin); r=d.get('result') or []; print(r[0]['id'] if r else '')")"
  if [[ -z "$CLOUDFLARE_ACCOUNT_ID" ]]; then
    echo "Error: Could not resolve Cloudflare Account ID from API token." >&2
    exit 1
  fi
  export CLOUDFLARE_ACCOUNT_ID
fi

echo "============================================================"
echo "  Northwest Mall Walkthrough — Deploy to Cloudflare"
echo "============================================================"
echo "CLI:     $CF_BIN"
echo "Account: $CLOUDFLARE_ACCOUNT_ID"

if [[ "${1:-}" == "--rebuild" ]]; then
  shift
  echo ""
  echo "[1/2] Running full Blender export & build..."
  if [[ $# -ge 1 ]]; then
    "$SCRIPT_DIR/rebuild.sh" "$1"
  else
    "$SCRIPT_DIR/rebuild.sh"
  fi
else
  echo ""
  echo "[1/2] Building production bundle..."
  cd "$SCRIPT_DIR"
  npm run build
fi

echo ""
echo "[2/2] Deploying ./dist to Cloudflare..."
cd "$SCRIPT_DIR"
"$CF_BIN" deploy ./dist --force
