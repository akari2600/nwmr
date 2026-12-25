---
name: blender-headless
description: >-
  Install, run, inspect, edit, and render Blender 5.3.1 scenes headlessly in
  cloud or Linux environments using the official Blender Lab MCP add-on and
  blmcp CLI tools. Use this skill whenever working with `.blend` files,
  running Blender Python scripts, verifying Northwest Mall geometry, or
  rendering verification views without a GUI.
---

# Headless Blender & Blender Lab MCP Workflow

This workflow is agent-agnostic and works in any headless Linux sandbox or
cloud container (including environments that do not run local stdio MCP
plugins).

## 1. Verify or Install the Environment

Check whether Blender, Git LFS models, and `blender-mcp-cli` are ready:

```bash
blender --version
blender-mcp-cli list | head -n 5
git lfs ls-files
```

If any command is missing—or if `git lfs ls-files` shows `-` instead of `*`
(meaning `.blend` files are still LFS pointers)—run the idempotent setup script
from the repository root:

```bash
bash .agents/skills/blender-headless/scripts/setup.sh
```

What [`setup.sh`](./scripts/setup.sh) installs (all under `$HOME/.local/`):
- System packages (`git-lfs`, headless X11/Mesa shared libs) via `apt-get` when
  on Debian/Ubuntu Linux.
- Git LFS pull so `model/Northwest Mall.blend` and `model/Palais Royal.blend`
  are real `.blend` files.
- Official **Blender 5.3.1** (`$HOME/.local/bin/blender`).
- Official **Blender Lab MCP add-on** (`v1.0.3` from
  `projects.blender.org/lab/blender_mcp`) built and enabled in Blender's
  `user_default` extension repository.
- Official **`blmcp`** package in `$HOME/.local/opt/blender-mcp-venv`,
  exposing both `blender-mcp` (standard stdio/HTTP MCP server for MCP-capable
  clients) and `blender-mcp-cli` (shell CLI wrapper for any agent).

## 2. Choose the Right Execution Mode

### A. Batch & Reproducible Scripts (Preferred for Rebuilds and Verification)

For deterministic repo tasks, invoke Blender directly or use the project's
coordinating script:

```bash
# Verify the committed master model (31 scenes, geometry, doors, cameras, no packed media)
python3 scripts/rebuild.py --verify

# Full clean reconstruction into exports/ (never overwrites model/)
python3 scripts/rebuild.py

# One-shot script against a blend file
blender --background --factory-startup --disable-autoexec \
  "model/Northwest Mall.blend" --python-exit-code 1 --python path/to/script.py
```

### B. Persistent Headless Session (Official Blender Lab MCP Add-on)

When doing iterative scene exploration, inspection, multi-step edits, or
looking up Blender Python API / manual documentation, run the official Blender
Lab add-on in background mode via [`blender_mcp_cli.py`](./scripts/blender_mcp_cli.py):

```bash
# 1. Start a persistent headless Blender daemon on 127.0.0.1:9876
blender-mcp-cli start "model/Northwest Mall.blend"

# 2. Check daemon health
blender-mcp-cli status

# 3. List all official Blender Lab MCP tools
blender-mcp-cli list

# 4. Call any official blmcp tool directly
blender-mcp-cli call get_blendfile_summary_datablocks
blender-mcp-cli call get_objects_summary
blender-mcp-cli call get_object_detail_summary name="View   /   Dining"
blender-mcp-cli call search_api_docs query="bmesh bevel" max_results=5
blender-mcp-cli call search_manual_docs query="cycles denoising" max_results=5

# 5. Execute Python inside the live Blender session (assign dict to `result`)
blender-mcp-cli exec "import bpy; result = {'scenes': [s.name for s in bpy.data.scenes]}"
blender-mcp-cli exec --file /tmp/edit.py

# 6. Render a Cycles CPU verification PNG (restores original scene settings)
blender-mcp-cli render /tmp/preview.png --width 640 --height 360 --samples 16

# 7. Stop the daemon when done
blender-mcp-cli stop
```

> **Clients with native stdio MCP support:** Because `setup.sh` also installs
> `blender-mcp` onto `PATH`, local MCP clients (e.g., Codex CLI, Antigravity
> App/CLI, Claude Code) can connect to the same running daemon using
> `command: "blender-mcp"` with `BLENDER_MCP_HOST=127.0.0.1` and
> `BLENDER_MCP_PORT=9876`.

## 3. Headless Gotchas & Rules

- **`--online-mode` is required in background mode:** The official Blender Lab
  add-on refuses to open its local TCP socket in `--background` mode unless
  `--online-mode` is passed. `blender-mcp-cli start` handles this automatically.
- **Background mode is synchronous only:** GUI/viewport tools
  (`get_screenshot_of_window_*`, `get_screenshot_of_area_as_image`,
  `jump_to_*`, and deferred viewport tools) do not run in `--background` mode.
  Use `blender-mcp-cli render /tmp/preview.png ...` (Cycles CPU) to generate
  visual checks and inspect the resulting PNG image.
- **Never call `bpy.ops.wm.read_factory_settings()` inside a live daemon:** It
  unloads the MCP add-on.
- **Save explicitly:** Live daemon edits live in memory until saved with
  `bpy.ops.wm.save_mainfile()` (or `bpy.ops.wm.save_as_mainfile(filepath=...)`).
- **Keep renders and scratch files outside the repo:** Write temporary PNGs and
  scripts to `/tmp/` (or an ignored directory like `exports/`). Never pack
  images, audio, or linked libraries into `model/Northwest Mall.blend`.
- **Always verify before committing model changes:**
  ```bash
  python3 scripts/rebuild.py --verify
  ```
