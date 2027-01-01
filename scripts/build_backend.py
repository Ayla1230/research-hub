"""Freeze the Research Hub service into a folder (build/backend/research-hub-backend/) for the desktop app.

A folder build, not --onefile: a one-file build unpacks itself into a new temp folder on every start, and antivirus
software scans those fresh files each time, which makes every start slow on Windows. A folder is installed and scanned once.

Needs PyInstaller: python -m pip install pyinstaller
The service uses only the standard library, so the web folder is the only data to bundle.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "backend"
WORK = ROOT / "build" / "pyinstaller"
NAME = "research-hub-backend"


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if subprocess.run([sys.executable, "-c", "import PyInstaller"], capture_output=True).returncode:
        raise SystemExit("PyInstaller not found. Run: python -m pip install pyinstaller")
    shutil.rmtree(OUT, ignore_errors=True)
    WORK.mkdir(parents=True, exist_ok=True)
    web = ROOT / "research_hub" / "web"
    # the web folder must sit next to server.py inside the bundle (server.py serves Path(__file__).with_name("web"))
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--noupx", "--name", NAME,
           "--distpath", str(OUT), "--workpath", str(WORK), "--specpath", str(WORK),
           "--paths", str(ROOT), "--collect-submodules", "research_hub",
           "--add-data", f"{web}{os.pathsep}research_hub/web",
           "--exclude-module", "tkinter",
           str(ROOT / "scripts" / "backend_entry.py")]
    subprocess.run(cmd, cwd=ROOT, check=True)
    exe = OUT / NAME / (NAME + (".exe" if os.name == "nt" else ""))
    print(f"Backend built: {exe}")


if __name__ == "__main__":
    main()
