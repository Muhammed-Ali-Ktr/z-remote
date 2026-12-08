"""Klavye metin girişi, kısayollar, medya tuşları ve işletim sistemi güç yönetimi."""

from __future__ import annotations

import ctypes
import platform
import subprocess
from typing import Iterable


class InputController:
    """pynput ve OS adaptörleri üzerinden klavye, medya ve güç komutlarını yürütür."""

    def __init__(self) -> None:
        from pynput.keyboard import Controller, Key

        self._kb = Controller()
        self._Key = Key
        self._os = platform.system()

        self._special_keys = {
            "enter": Key.enter,
            "return": Key.enter,
            "backspace": Key.backspace,
            "tab": Key.tab,
            "space": Key.space,
            "esc": Key.esc,
            "escape": Key.esc,
            "delete": Key.delete,
            "home": Key.home,
            "end": Key.end,
            "page_up": Key.page_up,
            "page_down": Key.page_down,
            "up": Key.up,
            "down": Key.down,
            "left": Key.left,
            "right": Key.right,
            "ctrl": Key.ctrl,
            "control": Key.ctrl,
            "alt": Key.alt,
            "shift": Key.shift,
            "win": Key.cmd,
            "cmd": Key.cmd,
            "super": Key.cmd,
            "f1": Key.f1,
            "f2": Key.f2,
            "f3": Key.f3,
            "f4": Key.f4,
            "f5": Key.f5,
            "f11": Key.f11,
        }

        self._media_keys = {
            "play_pause": getattr(Key, "media_play_pause", None),
            "next": getattr(Key, "media_next", None),
            "previous": getattr(Key, "media_previous", None),
            "volume_up": getattr(Key, "media_volume_up", None),
            "volume_down": getattr(Key, "media_volume_down", None),
            "volume_mute": getattr(Key, "media_volume_mute", None),
        }

    def _resolve_key(self, name: str):
        normalized = name.strip().lower()
        if normalized in self._special_keys:
            return self._special_keys[normalized]
        if len(name) == 1:
            return name
        return getattr(self._Key, normalized, None)

    def type_text(self, text: str) -> None:
        """Verilen Unicode metni aktif pencereye yazar."""
        if not text:
            return
        self._kb.type(text)

    def tap_key(self, key_name: str) -> bool:
        """Tek bir tuşa basıp bırakır."""
        key = self._resolve_key(key_name)
        if key is None:
            return False
        self._kb.press(key)
        self._kb.release(key)
        return True

    def hotkey(self, keys: Iterable[str]) -> bool:
        """Tuş kombinasyonunu (ör. ['ctrl', 'c']) sırayla basıp ters sırayla bırakır."""
        resolved = [self._resolve_key(k) for k in keys]
        resolved = [k for k in resolved if k is not None]
        if not resolved:
            return False

        pressed = []
        try:
            for key in resolved:
                self._kb.press(key)
                pressed.append(key)
        finally:
            for key in reversed(pressed):
                self._kb.release(key)
        return True

    def trigger_media(self, media_action: str) -> bool:
        """Medya ve ses tuşlarını tetikler."""
        key = self._media_keys.get(media_action.strip().lower())
        if key is None:
            return False
        self._kb.press(key)
        self._kb.release(key)
        return True

    def trigger_power(self, action: str) -> bool:
        """İzin verilen güvenli güç/oturum komutlarını (lock, sleep) çalıştırır."""
        cmd = action.strip().lower()
        if cmd == "lock":
            if self._os == "Windows":
                ctypes.windll.user32.LockWorkStation()
                return True
            if self._os == "Linux":
                subprocess.Popen(["loginctl", "lock-session"])
                return True
            if self._os == "Darwin":
                subprocess.Popen(["pmset", "displaysleepnow"])
                return True
        elif cmd == "sleep":
            if self._os == "Windows":
                ctypes.windll.powrprof.SetSuspendState(0, 1, 0)
                return True
            if self._os == "Linux":
                subprocess.Popen(["systemctl", "suspend"])
                return True
            if self._os == "Darwin":
                subprocess.Popen(["pmset", "sleepnow"])
                return True
        return False

    def execute_action(self, action: dict) -> bool:
        """Dinamik kumanda JSON'undan gelen aksiyonu güvenli şekilde yürütür."""
        action_type = str(action.get("type", "")).lower()
        if action_type == "media":
            return self.trigger_media(str(action.get("key", "")))
        if action_type == "key":
            return self.tap_key(str(action.get("key", "")))
        if action_type == "hotkey":
            keys = action.get("keys", [])
            return isinstance(keys, list) and self.hotkey([str(k) for k in keys])
        if action_type == "text":
            self.type_text(str(action.get("value", "")))
            return True
        if action_type == "power":
            return self.trigger_power(str(action.get("action", "")))
        return False
