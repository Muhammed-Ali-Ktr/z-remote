"""z-remote çekirdek modülleri ve HTTP/WebSocket entegrasyon testleri."""

from __future__ import annotations

import asyncio
import struct
import sys
import unittest
from dataclasses import dataclass, field
from unittest.mock import patch

from aiohttp import ClientSession

from server.app import OP_MOVE, OP_SCROLL, RemoteServer
from server.auth import AuthManager
from server.remotes_loader import load_remotes
from server.touchpad import PynputMouseDriver, TouchpadEngine


@dataclass
class FakeMouseDriver:
    moves: list[tuple[int, int]] = field(default_factory=list)
    clicks: list[tuple[str, int]] = field(default_factory=list)
    presses: list[str] = field(default_factory=list)
    releases: list[str] = field(default_factory=list)
    scrolls: list[tuple[int, int]] = field(default_factory=list)

    def move(self, dx: int, dy: int) -> None:
        self.moves.append((dx, dy))

    def click(self, button: str, count: int = 1) -> None:
        self.clicks.append((button, count))

    def press(self, button: str) -> None:
        self.presses.append(button)

    def release(self, button: str) -> None:
        self.releases.append(button)

    def scroll(self, dx: int, dy: int) -> None:
        self.scrolls.append((dx, dy))


class FakeInputController:
    def __init__(self) -> None:
        self.texts: list[str] = []
        self.keys: list[str] = []
        self.hotkeys: list[list[str]] = []
        self.actions: list[dict] = []

    def type_text(self, text: str) -> None:
        self.texts.append(text)

    def tap_key(self, key_name: str) -> bool:
        self.keys.append(key_name)
        return True

    def hotkey(self, keys) -> bool:
        self.hotkeys.append(list(keys))
        return True

    def execute_action(self, action: dict) -> bool:
        self.actions.append(action)
        return True


class CoreUnitTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform == "win32", "Windows fare girdisi")
    def test_windows_touchpad_sends_relative_mouse_motion(self) -> None:
        import ctypes
        from pynput._util.win32 import INPUT, MOUSEINPUT

        packets = []

        def record(count, pointer, size):
            event = ctypes.cast(pointer, ctypes.POINTER(INPUT)).contents
            motion = event.value.mi
            packets.append((count, size, event.type, motion.dwFlags, motion.dx, motion.dy))
            return count

        engine = TouchpadEngine(base_sensitivity=1, accel_factor=0)
        with patch("pynput._util.win32.SendInput", side_effect=record):
            engine.move(9, -4)
            engine.move(-3, 7)
        self.assertIsInstance(engine.driver, PynputMouseDriver)
        header = (1, ctypes.sizeof(INPUT), INPUT.MOUSE, MOUSEINPUT.MOVE)
        self.assertEqual(packets, [(*header, 9, -4), (*header, -3, 7)])

    def test_expiring_pin_preserves_registered_session(self) -> None:
        with patch("server.auth.time.monotonic", return_value=100):
            auth = AuthManager(pin="112233")
            token = auth.verify_pin("112233")
            self.assertEqual(auth.pairing_snapshot(), ("112233", 300))
        with patch("server.auth.time.monotonic", return_value=400):
            self.assertIsNone(auth.verify_pin("112233"))
            self.assertIsNone(auth.verify_pin("１２３４５６"))
            self.assertNotEqual(auth.pairing_snapshot()[0], "112233")
            self.assertTrue(auth.verify_token(token))

    def test_auth_pin_and_token(self) -> None:
        auth = AuthManager(pin="654321")
        self.assertIsNone(auth.verify_pin("000000"))
        token = auth.verify_pin("654321")
        self.assertIsNotNone(token)
        self.assertTrue(auth.verify_token(token))
        self.assertFalse(auth.verify_token("gecersiz"))

    def test_touchpad_subpixel_accumulation(self) -> None:
        drv = FakeMouseDriver()
        tp = TouchpadEngine(
            driver=drv, base_sensitivity=1.0, accel_factor=0.0, scroll_sensitivity=0.5
        )
        # 0.6 + 0.6 = 1.2 -> 1 px hareket, 0.2 birikir
        self.assertEqual(tp.move(0.6, 0.0), (0, 0))
        self.assertEqual(tp.move(0.6, 0.0), (1, 0))
        self.assertEqual(drv.moves, [(1, 0)])

        self.assertEqual(tp.scroll(0.0, 2.0), (0, 1))
        self.assertEqual(drv.scrolls, [(0, 1)])

    def test_load_builtin_remotes(self) -> None:
        remotes = load_remotes()
        ids = {r["id"] for r in remotes}
        self.assertTrue({"media", "presentation", "system"}.issubset(ids))


class ServerIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_reconnect_with_same_token_after_input_error(self) -> None:
        mouse = FakeMouseDriver()
        inputs = FakeInputController()
        server = RemoteServer(port=0, enable_mdns=False, touchpad=TouchpadEngine(driver=mouse),
                              input_ctrl=inputs)
        await server.start()
        self.addAsyncCleanup(server.stop)
        token = server.auth.verify_pin(server.auth.pin)
        url = f"http://127.0.0.1:{server.bound_port}/ws?token={token}"
        async with ClientSession() as http:
            async with http.ws_connect(url) as ws:
                await ws.send_json({"type": "click", "action": "down"})
                with patch.object(inputs, "type_text", side_effect=ValueError):
                    await ws.send_json({"type": "text", "value": "Merhaba"})
                    self.assertEqual(await ws.receive_json(timeout=2), {"type": "input_error"})
            self.assertEqual(mouse.releases, ["left"])
            async with http.ws_connect(url) as ws:
                await ws.send_bytes(struct.pack("!Bff", OP_MOVE, float("nan"), 0))
                await ws.send_json({"type": "text", "value": "Tekrar bağlandı"})
                await ws.send_json({"type": "ping"})
                self.assertEqual(await ws.receive_json(timeout=2), {"type": "pong"})
        self.assertEqual(mouse.moves, [])
        self.assertEqual(inputs.texts, ["Tekrar bağlandı"])

    async def test_drag_pause_volume_and_device_revocation(self) -> None:
        mouse = FakeMouseDriver()
        server = RemoteServer(port=0, enable_mdns=False, touchpad=TouchpadEngine(driver=mouse),
                              input_ctrl=FakeInputController())
        await server.start()
        self.addAsyncCleanup(server.stop)
        url = f"http://127.0.0.1:{server.bound_port}"
        first = server.auth.verify_pin(server.auth.pin)
        second = server.auth.verify_pin(server.auth.pin)
        async with ClientSession() as http:
            async with http.ws_connect(f"{url}/ws?token={first}") as a, http.ws_connect(f"{url}/ws?token={second}") as b:
                async def flush(ws):
                    await ws.send_json({"type": "ping"})
                    self.assertEqual(await ws.receive_json(timeout=2), {"type": "pong"})

                for ws in (a, b):
                    await ws.send_json({"type": "click", "action": "down"})
                    await flush(ws)
                self.assertEqual(mouse.presses, ["left"])
                await a.close()
                self.assertEqual(mouse.releases, [])
                server.set_paused(True)
                await flush(b)
                self.assertEqual(mouse.releases, ["left"])
                with patch("server.app.endpoint_volume", return_value=51) as volume:
                    await b.send_json({"type": "volume", "value": 30})
                    state = await b.receive_json(timeout=2)
                    self.assertTrue(state["paused"])
                    self.assertEqual(state["volume"], 51)
                    volume.assert_called_once_with(None)
                    server.set_paused(False)
                    await b.send_json({"type": "volume", "value": 30})
                    state = await b.receive_json(timeout=2)
                    self.assertFalse(state["paused"])
                    volume.assert_called_with(30)
                server.allow_power = False
                await b.send_json({"type": "action", "action": {"type": "POWER", "action": "lock"}})
                await b.send_json({"type": "click", "action": "down"})
                await flush(b)
                self.assertEqual(server.input_ctrl.actions, [])
                server.disconnect(second)
                await b.receive(timeout=2)
                self.assertTrue(b.closed)
                self.assertNotIn(second, server.devices)
                self.assertTrue(server.auth.verify_token(first))
                self.assertFalse(server.auth.verify_token(second))
                self.assertEqual(mouse.releases, ["left", "left"])
            async with http.get(f"{url}/api/remotes", headers={"Authorization": f"Bearer {second}"}) as resp:
                self.assertEqual(resp.status, 401)

    async def test_pair_remotes_and_websocket_flow(self) -> None:
        fake_mouse = FakeMouseDriver()
        fake_input = FakeInputController()
        server = RemoteServer(
            port=0,
            enable_mdns=False,
            auth=AuthManager(pin="112233"),
            touchpad=TouchpadEngine(
                driver=fake_mouse, base_sensitivity=1.0, accel_factor=0.0
            ),
            input_ctrl=fake_input,  # type: ignore[arg-type]
        )
        await server.start()
        try:
            base_url = f"http://127.0.0.1:{server.bound_port}"

            async with ClientSession() as session:
                # 1. HTML PWA sunuluyor mu
                async with session.get(f"{base_url}/") as resp:
                    self.assertEqual(resp.status, 200)
                    html = await resp.text()
                    self.assertIn("z-remote", html)

                # 2. Hatalı PIN reddediliyor mu
                async with session.post(
                    f"{base_url}/api/pair", json={"pin": "999999"}
                ) as resp:
                    self.assertEqual(resp.status, 401)

                # 3. Doğru PIN token dönüyor mu
                async with session.post(
                    f"{base_url}/api/pair", json={"pin": "112233"}
                ) as resp:
                    self.assertEqual(resp.status, 200)
                    token = (await resp.json())["token"]

                # 4. Dinamik kumandalar token ile geliyor mu
                async with session.get(
                    f"{base_url}/api/remotes",
                    headers={"Authorization": f"Bearer {token}"},
                ) as resp:
                    self.assertEqual(resp.status, 200)
                    data = await resp.json()
                    self.assertGreaterEqual(len(data["remotes"]), 3)

                # 5. WebSocket binary hareket + JSON tıklama/klavye/aksiyon
                async with session.ws_connect(f"{base_url}/ws?token={token}") as ws:
                    await ws.send_bytes(struct.pack("!Bff", OP_MOVE, 12.0, -5.0))
                    await ws.send_bytes(struct.pack("!Bff", OP_SCROLL, 0.0, 10.0))
                    await ws.send_json({"type": "click", "button": "left", "action": "tap"})
                    await ws.send_json({"type": "text", "value": "Merhaba"})
                    await ws.send_json(
                        {"type": "action", "action": {"type": "media", "key": "play_pause"}}
                    )
                    await ws.send_json({"type": "ping"})
                    pong = await ws.receive_json()
                    self.assertEqual(pong, {"type": "pong"})

            self.assertEqual(fake_mouse.moves, [(12, -5)])
            self.assertEqual(fake_mouse.clicks, [("left", 1)])
            self.assertEqual(fake_input.texts, ["Merhaba"])
            self.assertEqual(fake_input.actions, [{"type": "media", "key": "play_pause"}])
        finally:
            await server.stop()


if __name__ == "__main__":
    unittest.main()
