from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VENV_DIR = ROOT / ".venv"
REQUIREMENTS = ROOT / "requirements.txt"


def run(cmd: list[str], *, env: dict[str, str] | None = None) -> None:
    print(f"\n[run] {' '.join(cmd)}")
    subprocess.run(cmd, cwd=ROOT, check=True, env=env)


def get_venv_python() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def ensure_venv() -> Path:
    if not VENV_DIR.exists():
        print("[setup] .venv not found, creating virtual environment...")
        run([sys.executable, "-m", "venv", str(VENV_DIR)])
    else:
        print("[setup] Reusing existing virtual environment.")

    venv_python = get_venv_python()
    if not venv_python.exists():
        raise RuntimeError(f"Virtual environment python not found: {venv_python}")
    return venv_python


def main() -> None:
    print("=== Django local launcher ===")
    venv_python = ensure_venv()

    if REQUIREMENTS.exists():
        print("[setup] Installing dependencies...")
        run([str(venv_python), "-m", "pip", "install", "-r", str(REQUIREMENTS)])
    else:
        print("[warn] requirements.txt not found, skipping dependency install.")

    print("[setup] Applying migrations...")
    run([str(venv_python), "manage.py", "migrate"])

    print("[start] Launching Django dev server at http://127.0.0.1:8000/")
    print("[hint] Press Ctrl+C to stop.")
    run([str(venv_python), "manage.py", "runserver", "127.0.0.1:8000"])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[stop] Server stopped by user.")
        sys.exit(0)
