"""Dinamik JSON kumanda şemalarını yükleyen ve doğrulayan modül."""

from __future__ import annotations

import json
from pathlib import Path

from server import get_exe_dir, get_resource_path

ALLOWED_ACTION_TYPES = {"media", "key", "hotkey", "text", "power"}


def _validate_remote(data: object, fallback_id: str) -> dict | None:
    if not isinstance(data, dict):
        return None
    items = data.get("items")
    if not isinstance(items, list):
        return None

    clean_items = []
    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        action = item.get("action")
        if not isinstance(action, dict):
            continue
        if str(action.get("type", "")).lower() not in ALLOWED_ACTION_TYPES:
            continue

        clean_items.append(
            {
                "id": str(item.get("id", f"btn_{idx}")),
                "label": str(item.get("label", "Tuş")),
                "icon": str(item.get("icon", "smart_button")),
                "span": max(1, min(int(item.get("span", 1)), 4)),
                "variant": str(item.get("variant", "default")),
                "action": action,
            }
        )

    if not clean_items:
        return None

    return {
        "id": str(data.get("id", fallback_id)),
        "title": str(data.get("title", fallback_id.title())),
        "columns": max(1, min(int(data.get("columns", 3)), 4)),
        "items": clean_items,
    }


def load_remotes(extra_dirs: list[Path] | None = None) -> list[dict]:
    """Yerleşik ve kullanıcıya özel remotes/*.json şemalarını yükler."""
    search_dirs: list[Path] = [get_resource_path("remotes")]
    user_remotes = get_exe_dir() / "remotes"
    if user_remotes not in search_dirs:
        search_dirs.append(user_remotes)
    if extra_dirs:
        search_dirs.extend(extra_dirs)

    loaded: dict[str, dict] = {}
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        for json_file in sorted(directory.glob("*.json")):
            try:
                raw = json.loads(json_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            validated = _validate_remote(raw, json_file.stem)
            if validated:
                loaded[validated["id"]] = validated

    return list(loaded.values())
