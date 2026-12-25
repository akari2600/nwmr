#!/usr/bin/env bash
# Idempotent, non-interactive setup for headless Blender 5.3.1, Git LFS,
# the official Blender Lab MCP add-on, and the blmcp Python package / CLI.
set -euo pipefail

BLENDER_VERSION="${BLENDER_VERSION:-5.3.1}"
BLENDER_SERIES="${BLENDER_VERSION%.*}"
BLENDER_MCP_TAG="${BLENDER_MCP_TAG:-v1.0.3}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || pwd)"

OPT_DIR="$HOME/.local/opt"
BIN_DIR="$HOME/.local/bin"
BLENDER_DIR="$OPT_DIR/blender-${BLENDER_VERSION}"
MCP_SRC_DIR="$OPT_DIR/blender-mcp-src-${BLENDER_MCP_TAG}"
MCP_VENV_DIR="$OPT_DIR/blender-mcp-venv"
MCP_STAMP="$MCP_VENV_DIR/.installed_tag"

mkdir -p "$OPT_DIR" "$BIN_DIR"

# 1. Ensure ~/.local/bin is on PATH for non-interactive and login shells.
if [ -f "$HOME/.bashrc" ]; then
  sed -i '/case \$- in/,/esac/d' "$HOME/.bashrc" 2>/dev/null || true
fi
touch "$HOME/.bashrc"
grep -qxF 'export PATH="$HOME/.local/bin:$PATH"' "$HOME/.bashrc" || \
  echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
export PATH="$BIN_DIR:$PATH"

# 2. Install system prerequisites on Debian/Ubuntu Linux when missing.
OS="$(uname -s)"
ARCH="$(uname -m)"
if [ "$OS" = "Linux" ] && command -v apt-get >/dev/null 2>&1; then
  REQUIRED_PKGS=(
    git-lfs xz-utils
    libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6
    libgl1 libegl1 libglu1-mesa libegl-mesa0 libgl1-mesa-dri
  )
  MISSING_PKGS=()
  for pkg in "${REQUIRED_PKGS[@]}"; do
    if ! dpkg -s "$pkg" >/dev/null 2>&1; then
      MISSING_PKGS+=("$pkg")
    fi
  done
  if [ "${#MISSING_PKGS[@]}" -gt 0 ]; then
    SUDO=""
    if [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null 2>&1; then
      SUDO="sudo"
    fi
    $SUDO apt-get update -qq
    $SUDO DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "${MISSING_PKGS[@]}"
  fi
fi

# 3. Ensure Git LFS objects are materialized in the repository.
if command -v git-lfs >/dev/null 2>&1 && git -C "$REPO_ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git -C "$REPO_ROOT" lfs install --local >/dev/null 2>&1 || git -C "$REPO_ROOT" lfs install >/dev/null 2>&1 || true
  if git -C "$REPO_ROOT" lfs ls-files 2>/dev/null | grep -q ' - '; then
    git -C "$REPO_ROOT" lfs pull
  fi
fi

# 4. Install official Blender Linux x64 release into ~/.local/opt.
if [ "$OS" = "Linux" ] && [ "$ARCH" = "x86_64" ]; then
  if [ ! -x "$BLENDER_DIR/blender" ]; then
    TARBALL_URL="https://download.blender.org/release/Blender${BLENDER_SERIES}/blender-${BLENDER_VERSION}-linux-x64.tar.xz"
    TMP_TAR="$(mktemp /tmp/blender-${BLENDER_VERSION}-XXXXXX.tar.xz)"
    trap 'rm -f "$TMP_TAR"' EXIT
    echo "Downloading Blender ${BLENDER_VERSION}..."
    curl -fsSL "$TARBALL_URL" -o "$TMP_TAR"
    rm -rf "$BLENDER_DIR"
    mkdir -p "$BLENDER_DIR"
    tar -xJf "$TMP_TAR" --strip-components=1 -C "$BLENDER_DIR"
    rm -f "$TMP_TAR"
    trap - EXIT
  fi
  ln -sfn "$BLENDER_DIR/blender" "$BIN_DIR/blender"
elif ! command -v blender >/dev/null 2>&1; then
  echo "Unsupported platform for automatic Blender download (${OS}/${ARCH}). Install Blender ${BLENDER_VERSION} manually and place it on PATH." >&2
  exit 1
fi

# 5. Fetch official Blender Lab MCP source at pinned tag.
if [ ! -d "$MCP_SRC_DIR/addon/blender_mcp_addon" ] || [ ! -d "$MCP_SRC_DIR/mcp" ]; then
  rm -rf "$MCP_SRC_DIR"
  git clone --depth 1 --branch "$BLENDER_MCP_TAG" \
    https://projects.blender.org/lab/blender_mcp.git "$MCP_SRC_DIR"
fi

# 6. Build and install the official Blender Lab MCP extension if not already enabled.
if ! blender --background --command extension list 2>/dev/null | grep -q 'mcp \[installed\]'; then
  TMP_EXT_DIR="$(mktemp -d /tmp/blender-mcp-ext-XXXXXX)"
  trap 'rm -rf "$TMP_EXT_DIR"' EXIT
  blender --background --factory-startup --command extension build \
    --source-dir "$MCP_SRC_DIR/addon/blender_mcp_addon" \
    --output-filepath "$TMP_EXT_DIR/mcp.zip"
  blender --background --command extension install-file \
    --repo user_default --enable "$TMP_EXT_DIR/mcp.zip"
  rm -rf "$TMP_EXT_DIR"
  trap - EXIT
fi

# 7. Install blmcp Python package into an isolated venv.
if [ ! -x "$MCP_VENV_DIR/bin/blender-mcp" ] || [ "$(cat "$MCP_STAMP" 2>/dev/null || true)" != "$BLENDER_MCP_TAG" ]; then
  rm -rf "$MCP_VENV_DIR"
  if command -v uv >/dev/null 2>&1; then
    uv venv "$MCP_VENV_DIR" --python python3
    uv pip install --python "$MCP_VENV_DIR/bin/python" "$MCP_SRC_DIR/mcp"
  else
    python3 -m venv "$MCP_VENV_DIR"
    "$MCP_VENV_DIR/bin/pip" install --disable-pip-version-check "$MCP_SRC_DIR/mcp"
  fi
  printf '%s\n' "$BLENDER_MCP_TAG" > "$MCP_STAMP"
fi

# 8. Expose blender-mcp (stdio/HTTP MCP server) and blender-mcp-cli on PATH.
chmod +x "$SCRIPT_DIR/blender_mcp_cli.py"
ln -sfn "$MCP_VENV_DIR/bin/blender-mcp" "$BIN_DIR/blender-mcp"
ln -sfn "$SCRIPT_DIR/blender_mcp_cli.py" "$BIN_DIR/blender-mcp-cli"

echo "Ready: $(blender --version | head -n 1), blender-mcp (${BLENDER_MCP_TAG}), blender-mcp-cli"
