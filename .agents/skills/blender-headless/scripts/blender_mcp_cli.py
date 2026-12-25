#!/usr/bin/env python3
"""Agent-agnostic CLI wrapper for headless Blender + official Blender Lab MCP.

Manages a persistent headless Blender daemon (`blender --background --online-mode
--command blender_mcp`) and invokes any tool exposed by the official `blmcp`
package directly from the shell (without requiring an external MCP host).
"""
from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import os
import pkgutil
import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


def _ensure_venv_python() -> None:
    """Re-exec with the isolated blender-mcp venv Python if `blmcp` is missing."""
    try:
        import blmcp  # noqa: F401
        return
    except ImportError:
        pass

    venv_dir = Path(os.environ.get("BLENDER_MCP_VENV", Path.home() / ".local/opt/blender-mcp-venv"))
    venv_python = venv_dir / "bin" / "python"
    if venv_python.is_file() and Path(sys.prefix).resolve() != venv_dir.resolve():
        os.execv(str(venv_python), [str(venv_python), __file__, *sys.argv[1:]])
    raise SystemExit(
        "blmcp is not installed. Run: bash .agents/skills/blender-headless/scripts/setup.sh"
    )


def _state_file(port: int) -> Path:
    runtime_dir = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")
    return runtime_dir / f"blender-mcp-{port}.json"


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _port_open(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _find_blender() -> str:
    candidate = os.environ.get("BLENDER") or os.environ.get("BLENDER_PATH") or shutil.which("blender")
    if candidate and (Path(candidate).is_file() or shutil.which(candidate)):
        return candidate
    raise SystemExit(
        "blender executable not found on PATH. Run: bash .agents/skills/blender-headless/scripts/setup.sh"
    )


def _build_mcp():
    import blmcp.tools as tools_pkg
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP("blender-mcp")
    for _importer, modname, _ispkg in pkgutil.iter_modules(tools_pkg.__path__):
        if modname.endswith("_toolcode") or modname.startswith("_template_"):
            continue
        mod = importlib.import_module(f"blmcp.tools.{modname}")
        if hasattr(mod, "register"):
            mod.register(mcp)
    return mcp


def _parse_kv(items: list[str]) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for item in items:
        if "=" not in item:
            raise SystemExit(f"Expected key=value argument, got: {item!r}")
        key, raw = item.split("=", 1)
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            value = raw
        parsed[key] = value
    return parsed


def _serialize_tool_result(result: Any) -> Any:
    if isinstance(result, tuple) and len(result) == 2:
        content, structured = result
        if structured is not None:
            return structured
        result = content
    if isinstance(result, list):
        items = []
        for item in result:
            text = getattr(item, "text", None)
            if text is not None:
                try:
                    items.append(json.loads(text))
                except json.JSONDecodeError:
                    items.append(text)
            elif hasattr(item, "model_dump"):
                items.append(item.model_dump())
            else:
                items.append(item)
        return items[0] if len(items) == 1 else items
    return result


def cmd_start(args: argparse.Namespace) -> int:
    host, port = args.host, args.port
    state_path = _state_file(port)
    if _port_open(host, port):
        print(json.dumps({"status": "already_running", "host": host, "port": port}))
        return 0

    blender = _find_blender()
    cmd = [blender, "--background", "--online-mode"]
    blend_path: str | None = None
    if args.blend_file:
        p = Path(args.blend_file).expanduser().resolve()
        if not p.is_file():
            raise SystemExit(f"Blend file not found: {p}")
        with p.open("rb") as fh:
            if fh.read(7) == b"version":
                raise SystemExit(f"{p} is a Git LFS pointer. Run: git lfs pull")
        blend_path = str(p)
        cmd.append(blend_path)

    cmd.extend(["--command", "blender_mcp", "--host", host, "--port", str(port)])
    log_path = Path(args.log or f"/tmp/blender-mcp-{port}.log")
    log_path.parent.mkdir(parents=True, exist_ok=True)

    with log_path.open("wb") as log_fh:
        proc = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

    deadline = time.monotonic() + args.timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            tail = log_path.read_text(errors="replace")[-1500:]
            raise SystemExit(f"Blender exited early (code {proc.returncode}). Log:\n{tail}")
        if _port_open(host, port):
            state = {
                "pid": proc.pid,
                "host": host,
                "port": port,
                "blend_file": blend_path,
                "log": str(log_path),
            }
            state_path.write_text(json.dumps(state, indent=2) + "\n")
            print(json.dumps({"status": "started", **state}, indent=2))
            return 0
        time.sleep(0.25)

    try:
        proc.terminate()
    except OSError:
        pass
    tail = log_path.read_text(errors="replace")[-1500:]
    raise SystemExit(f"Timed out waiting for Blender MCP on {host}:{port}. Log:\n{tail}")


def cmd_stop(args: argparse.Namespace) -> int:
    state_path = _state_file(args.port)
    if not state_path.is_file():
        print(json.dumps({"status": "not_tracked", "port": args.port}))
        return 0
    state = json.loads(state_path.read_text())
    pid = int(state["pid"])
    if _pid_alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        for _ in range(20):
            if not _pid_alive(pid):
                break
            time.sleep(0.2)
        if _pid_alive(pid):
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
    state_path.unlink(missing_ok=True)
    print(json.dumps({"status": "stopped", "pid": pid, "port": args.port}))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    state_path = _state_file(args.port)
    state = json.loads(state_path.read_text()) if state_path.is_file() else {}
    pid = state.get("pid")
    alive = isinstance(pid, int) and _pid_alive(pid)
    listening = _port_open(args.host, args.port)
    print(
        json.dumps(
            {
                "host": args.host,
                "port": args.port,
                "listening": listening,
                "tracked_pid": pid,
                "tracked_pid_alive": alive,
                "blend_file": state.get("blend_file"),
                "log": state.get("log"),
            },
            indent=2,
        )
    )
    return 0 if listening else 1


def cmd_list(args: argparse.Namespace) -> int:
    mcp = _build_mcp()
    tools = asyncio.run(mcp.list_tools())
    if args.json:
        payload = [
            {
                "name": t.name,
                "description": (t.description or "").strip(),
                "inputSchema": t.inputSchema,
            }
            for t in tools
        ]
        print(json.dumps(payload, indent=2))
    else:
        for t in tools:
            first_line = (t.description or "").strip().splitlines()[0] if t.description else ""
            print(f"{t.name}: {first_line}")
    return 0


def cmd_call(args: argparse.Namespace) -> int:
    os.environ["BLENDER_MCP_HOST"] = args.host
    os.environ["BLENDER_MCP_PORT"] = str(args.port)
    tool_args: dict[str, Any] = {}
    if args.json_args:
        tool_args.update(json.loads(args.json_args))
    tool_args.update(_parse_kv(args.params))

    mcp = _build_mcp()
    result = asyncio.run(mcp.call_tool(args.tool, tool_args))
    output = _serialize_tool_result(result)
    print(json.dumps(output, indent=2, default=str))
    return 0


def cmd_exec(args: argparse.Namespace) -> int:
    os.environ["BLENDER_MCP_HOST"] = args.host
    os.environ["BLENDER_MCP_PORT"] = str(args.port)
    if args.file:
        code = Path(args.file).read_text(encoding="utf-8")
    elif args.code == "-" or args.code is None:
        code = sys.stdin.read()
    else:
        code = args.code

    from blmcp.tools_helpers.connection import send_code

    resp = send_code(code, strict_json=False)
    print(json.dumps(resp, indent=2, default=str))
    return 0 if resp.get("status") == "ok" else 1


def cmd_render(args: argparse.Namespace) -> int:
    os.environ["BLENDER_MCP_HOST"] = args.host
    os.environ["BLENDER_MCP_PORT"] = str(args.port)
    out_path = str(Path(args.output).expanduser().resolve())
    code = f"""
import bpy
scene = bpy.data.scenes.get({args.scene!r}) if {args.scene!r} else bpy.context.scene
if scene is None:
    raise ValueError("Scene not found: " + str({args.scene!r}))

orig_scene = bpy.context.window.scene if bpy.context.window else None
orig_camera = scene.camera
orig_engine = scene.render.engine
orig_device = getattr(scene.cycles, 'device', None)
orig_samples = getattr(scene.cycles, 'samples', None)
orig_denoise = getattr(scene.cycles, 'use_denoising', None)
orig_x, orig_y = scene.render.resolution_x, scene.render.resolution_y
orig_pct = scene.render.resolution_percentage
orig_fp = scene.render.filepath
orig_fmt = scene.render.image_settings.file_format

try:
    if {args.camera!r}:
        cam = bpy.data.objects.get({args.camera!r})
        if cam is None:
            raise ValueError("Camera not found: " + str({args.camera!r}))
        scene.camera = cam
    if scene.camera is None:
        raise ValueError("Active scene has no camera; pass --camera NAME")
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = {int(args.samples)}
    if {not args.no_denoise!r}:
        try:
            scene.cycles.use_denoising = True
        except Exception:
            scene.cycles.use_denoising = False
    else:
        scene.cycles.use_denoising = False
    scene.render.resolution_x = {int(args.width)}
    scene.render.resolution_y = {int(args.height)}
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = {out_path!r}
    bpy.ops.render.render(write_still=True, scene=scene.name)
    result = {{
        'output': {out_path!r},
        'scene': scene.name,
        'camera': scene.camera.name,
        'resolution': [{int(args.width)}, {int(args.height)}],
        'samples': {int(args.samples)},
    }}
finally:
    scene.camera = orig_camera
    scene.render.engine = orig_engine
    if orig_device is not None:
        scene.cycles.device = orig_device
    if orig_samples is not None:
        scene.cycles.samples = orig_samples
    if orig_denoise is not None:
        scene.cycles.use_denoising = orig_denoise
    scene.render.resolution_x, scene.render.resolution_y = orig_x, orig_y
    scene.render.resolution_percentage = orig_pct
    scene.render.filepath = orig_fp
    scene.render.image_settings.file_format = orig_fmt
    if orig_scene is not None and bpy.context.window:
        bpy.context.window.scene = orig_scene
"""
    from blmcp.tools_helpers.connection import send_code

    resp = send_code(code, strict_json=True)
    print(json.dumps(resp, indent=2, default=str))
    return 0 if resp.get("status") == "ok" else 1


def main() -> int:
    _ensure_venv_python()

    default_host = os.environ.get("BLENDER_MCP_HOST", "127.0.0.1")
    default_port = int(os.environ.get("BLENDER_MCP_PORT", "9876"))

    parser = argparse.ArgumentParser(
        prog="blender-mcp-cli",
        description="Control headless Blender via the official Blender Lab MCP add-on and blmcp tools.",
    )
    parser.add_argument("--host", default=default_host, help="Blender MCP add-on host (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=default_port, help="Blender MCP add-on port (default: 9876).")
    sub = parser.add_subparsers(dest="command", required=True)

    p_start = sub.add_parser("start", help="Start a persistent headless Blender MCP daemon.")
    p_start.add_argument("blend_file", nargs="?", help="Optional .blend file to open.")
    p_start.add_argument("--timeout", type=float, default=30.0, help="Startup timeout in seconds.")
    p_start.add_argument("--log", help="Log file path (default: /tmp/blender-mcp-<port>.log).")
    p_start.set_defaults(func=cmd_start)

    p_stop = sub.add_parser("stop", help="Stop the tracked headless Blender MCP daemon.")
    p_stop.set_defaults(func=cmd_stop)

    p_status = sub.add_parser("status", help="Check whether the headless Blender MCP daemon is listening.")
    p_status.set_defaults(func=cmd_status)

    p_list = sub.add_parser("list", help="List all official blmcp tools.")
    p_list.add_argument("--json", action="store_true", help="Print full JSON schemas.")
    p_list.set_defaults(func=cmd_list)

    p_call = sub.add_parser("call", help="Invoke any official blmcp tool by name.")
    p_call.add_argument("tool", help="Tool name (see `blender-mcp-cli list`).")
    p_call.add_argument("--json", dest="json_args", help="Tool arguments as a JSON object.")
    p_call.add_argument("params", nargs="*", help="Tool arguments as key=value pairs.")
    p_call.set_defaults(func=cmd_call)

    p_exec = sub.add_parser("exec", help="Execute Python code inside the running Blender daemon.")
    p_exec.add_argument("code", nargs="?", help="Inline Python code, or '-' to read stdin.")
    p_exec.add_argument("-f", "--file", help="Path to a Python script file to execute.")
    p_exec.set_defaults(func=cmd_exec)

    p_render = sub.add_parser("render", help="Render a Cycles CPU verification PNG without changing scene settings.")
    p_render.add_argument("output", help="Output PNG path (e.g. /tmp/preview.png).")
    p_render.add_argument("--scene", help="Scene name (defaults to active scene).")
    p_render.add_argument("--camera", help="Camera object name (defaults to scene camera).")
    p_render.add_argument("--width", type=int, default=640, help="Render width in pixels.")
    p_render.add_argument("--height", type=int, default=360, help="Render height in pixels.")
    p_render.add_argument("--samples", type=int, default=16, help="Cycles CPU sample count.")
    p_render.add_argument("--no-denoise", action="store_true", help="Disable Cycles denoising.")
    p_render.set_defaults(func=cmd_render)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
