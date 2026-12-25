"""PWA ikonlarını üretir ve PyInstaller ile tek dosya z-remote.exe oluşturur."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from generate_icons import generate_icons

ROOT = Path(__file__).resolve().parent


def build() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ico_path = generate_icons()
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "z-remote",
        "--icon",
        str(ico_path),
        "--add-data",
        f"{ROOT / 'web'};web",
        "--add-data",
        f"{ROOT / 'remotes'};remotes",
        "--add-data",
        f"{ROOT / 'VERSION'};.",
        "--hidden-import",
        "pynput.keyboard._win32",
        "--hidden-import",
        "pynput.mouse._win32",
        "--hidden-import",
        "pystray._win32",
        str(ROOT / "main.py"),
    ]
    print("Çalıştırılıyor:", " ".join(cmd))
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    print(f"\nBaşarılı! Çıktı: {ROOT / 'dist' / 'z-remote.exe'}")


if __name__ == "__main__":
    build()
