"""Dokunmatik yüzey (Touchpad) hareket, ivme ve kaydırma motoru."""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from typing import Protocol


class MouseDriver(Protocol):
    """İşletim sistemi fare sürücüsü soyutlaması (test edilebilirlik için)."""

    def move(self, dx: int, dy: int) -> None: ...
    def click(self, button: str, count: int = 1) -> None: ...
    def press(self, button: str) -> None: ...
    def release(self, button: str) -> None: ...
    def scroll(self, dx: int, dy: int) -> None: ...


class PynputMouseDriver:
    """pynput tabanlı çapraz platform fare sürücüsü."""

    def __init__(self) -> None:
        from pynput.mouse import Button, Controller

        self._controller = Controller()
        self._move = self._move_windows if sys.platform == "win32" else self._controller.move
        self._buttons = {
            "left": Button.left,
            "right": Button.right,
            "middle": Button.middle,
        }

    def _resolve(self, button: str):
        return self._buttons.get(button, self._buttons["left"])

    def move(self, dx: int, dy: int) -> None:
        self._move(dx, dy)

    @staticmethod
    def _move_windows(dx: int, dy: int) -> None:
        # Windows tarafında pynput.move yalnızca SetCursorPos çağırır.
        # Hareket de tıklamalar gibi sistemin fare girdi akışından geçmeli.
        import ctypes
        from pynput._util.win32 import INPUT, INPUT_union, MOUSEINPUT, SendInput

        motion = MOUSEINPUT(dx=dx, dy=dy, dwFlags=MOUSEINPUT.MOVE)
        event = INPUT(type=INPUT.MOUSE, value=INPUT_union(mi=motion))
        SendInput(1, ctypes.byref(event), ctypes.sizeof(event))

    def click(self, button: str, count: int = 1) -> None:
        self._controller.click(self._resolve(button), count)

    def press(self, button: str) -> None:
        self._controller.press(self._resolve(button))

    def release(self, button: str) -> None:
        self._controller.release(self._resolve(button))

    def scroll(self, dx: int, dy: int) -> None:
        self._controller.scroll(dx, dy)


@dataclass
class TouchpadEngine:
    """Delta tabanlı imleç ivmelenmesi, alt-piksel biriktirme ve scroll motoru."""

    driver: MouseDriver = field(default_factory=PynputMouseDriver)
    base_sensitivity: float = 1.35
    accel_factor: float = 0.045
    max_speed_boost: float = 35.0
    scroll_sensitivity: float = 0.12

    _acc_x: float = 0.0
    _acc_y: float = 0.0
    _scroll_acc_x: float = 0.0
    _scroll_acc_y: float = 0.0

    def move(self, dx: float, dy: float) -> tuple[int, int]:
        """Ham delta değerlerini ivme eğrisinden geçirip imleci taşır."""
        if not (math.isfinite(dx) and math.isfinite(dy)):
            return (0, 0)

        speed = math.hypot(dx, dy)
        gain = self.base_sensitivity * (
            1.0 + self.accel_factor * min(speed, self.max_speed_boost)
        )

        self._acc_x += dx * gain
        self._acc_y += dy * gain

        ix = int(self._acc_x)
        iy = int(self._acc_y)
        if ix != 0 or iy != 0:
            self._acc_x -= ix
            self._acc_y -= iy
            self.driver.move(ix, iy)
        return (ix, iy)

    def scroll(self, dx: float, dy: float) -> tuple[int, int]:
        """İki parmak kaydırma deltasını alt-piksel biriktirerek uygular."""
        if not (math.isfinite(dx) and math.isfinite(dy)):
            return (0, 0)

        self._scroll_acc_x += dx * self.scroll_sensitivity
        self._scroll_acc_y += dy * self.scroll_sensitivity

        sx = int(self._scroll_acc_x)
        sy = int(self._scroll_acc_y)
        if sx != 0 or sy != 0:
            self._scroll_acc_x -= sx
            self._scroll_acc_y -= sy
            self.driver.scroll(sx, sy)
        return (sx, sy)

    def handle_click(self, button: str = "left", action: str = "tap") -> None:
        """Tıklama, çift tıklama veya sürükleme (down/up) olaylarını uygular."""
        if action == "tap":
            self.driver.click(button, 1)
        elif action == "double":
            self.driver.click(button, 2)
        elif action == "down":
            self.driver.press(button)
        elif action == "up":
            self.driver.release(button)

    def reset(self) -> None:
        """Birikmiş alt-piksel kalıntılarını sıfırlar."""
        self._acc_x = 0.0
        self._acc_y = 0.0
        self._scroll_acc_x = 0.0
        self._scroll_acc_y = 0.0
