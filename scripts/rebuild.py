"""Reconstruct into exports/ from the scaled plan and camera measurements.

The versioned Blender project is never overwritten. Only Blender and Python's
standard library are required. Blender supplies its own NumPy.
"""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "exports"
MASTER = ROOT / "model" / "Northwest Mall.blend"
DEFAULT_MAC = "/Applications/Blender.app/Contents/MacOS/Blender"


def run(*args):
    print(" •", " ".join(map(str, args)), flush=True)
    subprocess.run(args, cwd=ROOT, check=True)


def blender(script, model=None):
    program = os.environ.get("BLENDER") or shutil.which("blender") or DEFAULT_MAC
    if not shutil.which(program):
        raise SystemExit("Set BLENDER to your Blender 5.3 executable.")
    args = [program, "--background", "--factory-startup", "--disable-autoexec"]
    if model is not None:
        if not model.is_file():
            raise SystemExit(f"Missing {model}. Run the full rebuild or git lfs pull.")
        with model.open("rb") as file:
            if file.read(7) == b"version":
                raise SystemExit("Only the LFS pointer is present. Run git lfs pull.")
        args.append(model)
    run(*args, "--python-exit-code", "1", "--python", HERE / script)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Check the committed model only")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    if args.verify:
        blender("mall/verify.py", MASTER)
        return
    run(sys.executable, HERE / "mall/layout.py")
    blender("mall/walls.py")
    blender("mall/check_walls.py", OUT / "Walls.blend")
    blender("exterior.py")
    blender("court/build.py", OUT / "Exterior.blend")
    blender("mall/assemble.py", OUT / "Center Court.blend")
    blender("mall/verify.py", OUT / MASTER.name)
    print("Verified", OUT / MASTER.name)


if __name__ == "__main__":
    main()
