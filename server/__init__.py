"""z-remote masaüstü sunucu paketi."""

from __future__ import annotations

import sys
from pathlib import Path


def get_base_dir() -> Path:
    """Kaynak dosyaların (web/, remotes/) bulunduğu kök dizini döndürür."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parent.parent


def get_exe_dir() -> Path:
    """Çalıştırılabilir dosyanın (veya proje kökünün) bulunduğu dizini döndürür."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_resource_path(*parts: str) -> Path:
    """Paket içi bir kaynağın tam yolunu döndürür."""
    return get_base_dir().joinpath(*parts)


VERSION = get_resource_path("VERSION").read_text(encoding="utf-8").strip()
