"""aiohttp tabanlı HTTP (PWA) + düşük gecikmeli WebSocket sunucusu."""

from __future__ import annotations

import asyncio
import json
import platform
import socket
import struct
import time
from datetime import datetime
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from aiohttp import WSMsgType, web

from server import VERSION, get_resource_path
from server.microphone import Microphone
from server.audio import endpoint_volume
from server.auth import AuthManager
from server.discovery import MdnsAdvertiser, get_local_ip
from server.input_control import InputController
from server.remotes_loader import load_remotes
from server.touchpad import TouchpadEngine

OP_MOVE = 1
OP_SCROLL = 2


@dataclass
class RemoteServer:
    """Tüm masaüstü sunucu bileşenlerini koordine eden ana sunucu sınıfı."""

    port: int = 9002
    udp_port: int = 9001
    enable_mdns: bool = True
    auth: AuthManager = field(default_factory=AuthManager)
    touchpad: TouchpadEngine = field(default_factory=TouchpadEngine)
    input_ctrl: InputController = field(default_factory=InputController)
    web_dir: Path = field(default_factory=lambda: get_resource_path("web"))
    on_clients_changed: Callable[[int], None] | None = None

    _runner: web.AppRunner | None = None
    _mdns: MdnsAdvertiser | None = None
    _active_ws: set[web.WebSocketResponse] = field(default_factory=set)
    _bound_port: int | None = None

    mic: Microphone = field(default_factory=Microphone)
    paused: bool = False
    allow_power: bool = True
    devices: dict[str, tuple[str, str, str]] = field(default_factory=dict, repr=False)
    sessions: dict[web.WebSocketResponse, str] = field(default_factory=dict, repr=False)
    _held: dict[str, set[web.WebSocketResponse]] = field(default_factory=dict, repr=False)
    _pair_failures: dict[str, tuple[int, float]] = field(default_factory=dict, repr=False)
    loop: asyncio.AbstractEventLoop | None = field(default=None, init=False, repr=False)

    @property
    def host_ip(self) -> str:
        return get_local_ip()

    @property
    def bound_port(self) -> int:
        return self._bound_port if self._bound_port is not None else self.port

    @property
    def pair_url(self) -> str:
        return self.auth.build_pair_url(self.host_ip, self.bound_port)

    @property
    def client_count(self) -> int:
        return len(self._active_ws)

    def _notify_clients(self) -> None:
        if self.on_clients_changed:
            self.on_clients_changed(len(self._active_ws))

    def build_app(self) -> web.Application:
        app = web.Application(client_max_size=16 * 1024)
        app.router.add_get("/", self._handle_index)
        app.router.add_get("/api/info", self._handle_info)
        app.router.add_post("/api/pair", self._handle_pair)
        app.router.add_get("/api/remotes", self._handle_remotes)
        app.router.add_get("/ws", self._handle_ws)

        if self.web_dir.is_dir():
            app.router.add_static("/", path=self.web_dir, show_index=False)
        return app

    async def _handle_index(self, request: web.Request) -> web.StreamResponse:
        index_file = self.web_dir / "index.html"
        if not index_file.is_file():
            return web.Response(text="PWA arayüzü bulunamadı.", status=404)
        return web.FileResponse(index_file)

    async def _handle_info(self, request: web.Request) -> web.Response:
        return web.json_response(
            {
                "name": socket.gethostname(),
                "os": platform.system(),
                "version": VERSION,
            }, headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"}
        )

    async def _handle_pair(self, request: web.Request) -> web.Response:
        try:
            body = await request.json()
        except (ValueError, UnicodeError):
            return web.json_response({"error": "Geçersiz istek"}, status=400)
        if not isinstance(body, dict):
            return web.json_response({"error": "Geçersiz istek"}, status=400)

        now = time.monotonic()
        peer = request.remote or ""
        failures, deadline = self._pair_failures.get(peer, (0, now + 60))
        if deadline <= now:
            failures, deadline = 0, now + 60
        if failures >= 10:
            return web.json_response({"error": "Bir dakika sonra tekrar deneyin."}, status=429)
        pin = str(body.get("pin", ""))
        token = self.auth.verify_pin(pin)
        if not token:
            if len(self._pair_failures) >= 256:
                self._pair_failures = {ip: item for ip, item in self._pair_failures.items() if item[1] > now}
            self._pair_failures[peer] = failures + 1, deadline
            return web.json_response({"error": "PIN hatalı"}, status=401)
        self._pair_failures.pop(peer, None)
        return web.json_response({"token": token}, headers={"Cache-Control": "no-store"})

    def _extract_token(self, request: web.Request) -> str | None:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            return auth_header[7:].strip()
        return request.query.get("token")

    async def _handle_remotes(self, request: web.Request) -> web.Response:
        token = self._extract_token(request)
        if not self.auth.verify_token(token):
            return web.json_response({"error": "Yetkisiz erişim"}, status=401)
        return web.json_response({"remotes": load_remotes()}, headers={"Cache-Control": "no-store"})

    async def _handle_ws(self, request: web.Request) -> web.StreamResponse:
        token = self._extract_token(request)
        if not self.auth.verify_token(token):
            return web.Response(text="Yetkisiz erişim", status=401)

        # Düşük gecikme için Nagle algoritmasını devre dışı bırak
        if request.transport is not None:
            sock = request.transport.get_extra_info("socket")
            if sock is not None:
                try:
                    sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                except OSError:
                    pass

        ws = web.WebSocketResponse(heartbeat=20.0, timeout=2.0, max_msg_size=64 * 1024)
        await ws.prepare(request)
        if not self.auth.verify_token(token):
            await ws.close(code=1008)
            return ws

        agent = request.headers.get("User-Agent", "")
        device = next((name for name in ("Android", "iPhone", "iPad", "Windows", "Linux", "Mac") if name in agent), "Tarayıcı")
        self.sessions[ws] = token
        self.devices[token] = (device, request.remote or "—", "Bağlı")
        self._active_ws.add(ws)
        self._notify_clients()

        try:
            async for msg in ws:
                if not self.auth.verify_token(token):
                    await ws.close(code=1008)
                    break
                if msg.type == WSMsgType.BINARY and not self.paused:
                    if not self.mic.feed(ws, msg.data):
                        self._handle_binary_frame(msg.data)
                elif msg.type == WSMsgType.TEXT:
                    try:
                        await self._handle_text_frame(ws, msg.data)
                    except (ValueError, OSError):
                        await ws.send_json({"type": "input_error"})
                elif msg.type == WSMsgType.ERROR:
                    break
        finally:
            self.mic.stop(ws)
            self.sessions.pop(ws, None)
            self._release_buttons(ws)
            if self.auth.verify_token(token) and token not in self.sessions.values():
                self.devices[token] = (device, request.remote or "—", datetime.now().strftime("%H:%M"))
            self._active_ws.discard(ws)
            if not self._active_ws:
                self.touchpad.reset()
            self._notify_clients()

        return ws

    def _handle_binary_frame(self, data: bytes) -> None:
        if len(data) != 9:
            return
        opcode, x, y = struct.unpack("!Bff", data)
        if opcode == OP_MOVE:
            self.touchpad.move(x, y)
        elif opcode == OP_SCROLL:
            self.touchpad.scroll(x, y)

    async def _handle_text_frame(self, ws: web.WebSocketResponse, raw: str) -> None:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return

        if not isinstance(payload, dict):
            return
        msg_type = payload.get("type")
        if msg_type in ("state", "volume"):
            value = payload.get("value") if msg_type == "volume" and not self.paused else None
            level = await asyncio.to_thread(endpoint_volume, value)
            if not ws.closed:
                await ws.send_json({"type": "state", "volume": level, "paused": self.paused,
                                    "allow_power": self.allow_power})
            return
        if msg_type == "ping":
            await ws.send_json({"type": "pong"})
            return
        if self.paused:
            return
        if msg_type == "mic_start":
            error = self.mic.start(ws)
            await ws.send_json({"type": "mic", "error": error})
        elif msg_type == "mic_stop":
            self.mic.stop(ws)
        elif msg_type == "library":
            from server.libraries import open_library
            if not open_library(payload.get("kind")):
                await ws.send_json({"type": "input_error"})
        elif msg_type == "click":
            self._click(ws, str(payload.get("button", "left")), str(payload.get("action", "tap")))
        elif msg_type == "text":
            self.input_ctrl.type_text(str(payload.get("value", "")))
        elif msg_type == "key":
            self.input_ctrl.tap_key(str(payload.get("key", "")))
        elif msg_type == "hotkey":
            keys = payload.get("keys", [])
            if isinstance(keys, list):
                self.input_ctrl.hotkey([str(k) for k in keys])
        elif msg_type == "action":
            action = payload.get("action")
            if isinstance(action, dict) and (self.allow_power or str(action.get("type")).lower() != "power"):
                self.input_ctrl.execute_action(action)

    def _click(self, ws: web.WebSocketResponse, button: str, action: str) -> None:
        if button not in ("left", "right", "middle"):
            return
        owners = self._held.get(button)
        if action == "down":
            if not owners:
                self.touchpad.handle_click(button, "down")
                self._held[button] = {ws}
            else:
                owners.add(ws)
        elif action == "up" and owners and ws in owners:
            owners.remove(ws)
            if not owners:
                del self._held[button]
                self.touchpad.handle_click(button, "up")
        elif action in ("tap", "double") and not owners:
            self.touchpad.handle_click(button, action)

    def _release_buttons(self, ws: web.WebSocketResponse) -> None:
        for button in tuple(self._held):
            self._click(ws, button, "up")

    def set_paused(self, paused: bool) -> None:
        def update():
            self.paused = paused
            if paused:
                for ws in self.sessions:
                    self.mic.stop(ws)
                    self._release_buttons(ws)
                self.touchpad.reset()
            self._notify_clients()

        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(update)
        else:
            update()

    async def _revoke(self, token: str) -> None:
        self.auth.revoke(token)
        self.devices.pop(token, None)
        sockets = [ws for ws, session in self.sessions.items() if session == token]
        for ws in sockets:
            self._release_buttons(ws)
        await asyncio.gather(*(ws.close(code=1008) for ws in sockets))
        self._notify_clients()

    def disconnect(self, token: str) -> None:
        if self.loop and self.loop.is_running():
            asyncio.run_coroutine_threadsafe(self._revoke(token), self.loop)

    async def start(self) -> None:
        self.loop = asyncio.get_running_loop()
        app = self.build_app()
        self._runner = web.AppRunner(app, access_log=None)
        await self._runner.setup()
        site = web.TCPSite(self._runner, "0.0.0.0", self.port)
        await site.start()

        if site._server and site._server.sockets:
            self._bound_port = site._server.sockets[0].getsockname()[1]

        if self.enable_mdns:
            self._mdns = MdnsAdvertiser(port=self.bound_port, udp_port=self.udp_port)
            await asyncio.to_thread(self._mdns.start)

    async def stop(self) -> None:
        for ws in list(self._active_ws):
            await ws.close()
        self._active_ws.clear()

        if self._mdns is not None:
            mdns = self._mdns
            self._mdns = None
            await asyncio.to_thread(mdns.stop)

        if self._runner is not None:
            await self._runner.cleanup()
            self._runner = None
        self._bound_port = None
        self.loop = None


