"""Süreli eşleştirme PIN'i ve sunucu oturumlarının doğrulanması."""

from __future__ import annotations

import hmac
import math
import secrets
import threading
import time
from dataclasses import dataclass, field

PIN_LIFETIME = 300


def _new_pin() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


@dataclass
class AuthManager:
    pin: str = field(default_factory=_new_pin)
    _tokens: set[str] = field(default_factory=set, repr=False)
    _expires: float = field(default_factory=lambda: time.monotonic() + PIN_LIFETIME)
    _lock: threading.RLock = field(default_factory=threading.RLock, repr=False)

    def regenerate_pin(self) -> str:
        with self._lock:
            previous = self.pin
            while self.pin == previous:
                self.pin = _new_pin()
            self._expires = time.monotonic() + PIN_LIFETIME
            return self.pin

    def pairing_snapshot(self) -> tuple[str, int]:
        with self._lock:
            if self._expires <= time.monotonic():
                self.regenerate_pin()
            return self.pin, max(0, math.ceil(self._expires - time.monotonic()))

    def verify_pin(self, candidate: str) -> str | None:
        candidate = candidate.strip()
        if not candidate.isascii() or len(candidate) != 6:
            return None
        with self._lock:
            pin, _ = self.pairing_snapshot()
            if not hmac.compare_digest(candidate, pin):
                return None
            token = secrets.token_urlsafe(24)
            self._tokens.add(token)
            return token

    def verify_token(self, token: str | None) -> bool:
        with self._lock:
            return token in self._tokens

    def revoke(self, token: str) -> None:
        with self._lock:
            self._tokens.discard(token)

    def revoke_all(self) -> None:
        with self._lock:
            self._tokens.clear()

    def build_pair_url(self, host: str, port: int) -> str:
        pin, _ = self.pairing_snapshot()
        return f"http://{host}:{port}/?pin={pin}"
