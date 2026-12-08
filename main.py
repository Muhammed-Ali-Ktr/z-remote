"""z-remote masaüstü sunucusu giriş noktası."""

from __future__ import annotations

import argparse
import asyncio
import sys
import threading
from collections.abc import Callable

from server.app import RemoteServer
from server.desktop_instance import desktop_instance


def run_headless(port: int) -> None:
    """GUI olmadan sunucuyu terminal modunda çalıştırır (test veya sunucu ortamları için)."""
    server = RemoteServer(port=port)

    async def runner() -> None:
        await server.start()
        try:
            while True:
                pin, remaining = server.auth.pairing_snapshot()
                print(f"z-remote çalışıyor: {server.pair_url}", flush=True)
                print(f"PIN: {pin}", flush=True)
                await asyncio.sleep(max(1, remaining))
        finally:
            await server.stop()

    try:
        asyncio.run(runner())
    except KeyboardInterrupt:
        pass


def run_gui(port: int) -> None:
    """Sistem tepsisi ikonu + QR penceresi ile masaüstü uygulamasını başlatır."""
    executable = sys.executable if getattr(sys, "frozen", False) else __file__
    with desktop_instance(executable, port) as show_requested:
        if show_requested is not None:
            _run_desktop(port, show_requested)


def _run_desktop(port: int, show_requested: Callable[[], bool]) -> None:
    from server.tray_ui import DesktopTrayApp

    loop = asyncio.new_event_loop()
    server = RemoteServer(port=port)
    ready = threading.Event()
    stop_future: asyncio.Future | None = None
    startup_errors: list[Exception] = []

    def server_thread() -> None:
        nonlocal stop_future
        asyncio.set_event_loop(loop)
        stop_future = loop.create_future()

        async def lifecycle() -> None:
            try:
                try:
                    await server.start()
                except Exception as error:
                    startup_errors.append(error)
                    return
                finally:
                    ready.set()
                await stop_future
            finally:
                await server.stop()

        try:
            loop.run_until_complete(lifecycle())
        finally:
            loop.close()

    thread = threading.Thread(target=server_thread, daemon=True)
    thread.start()
    ready.wait()
    if startup_errors:
        from tkinter import messagebox

        messagebox.showerror("Z-Remote", f"Sunucu {port} numaralı bağlantı noktasında "
                             f"başlatılamadı. Z-Remote zaten açık olabilir.\n\n{startup_errors[0]}")
        return

    def stop_server() -> None:
        if stop_future and not stop_future.done():
            loop.call_soon_threadsafe(stop_future.set_result, None)
        thread.join(timeout=3.0)

    ui = DesktopTrayApp(server=server, on_quit=stop_server, show_requested=show_requested)
    server.on_clients_changed = ui.notify_clients_changed
    ui.run()


def main() -> None:
    parser = argparse.ArgumentParser(description="z-remote Masaüstü Sunucusu")
    parser.add_argument("--port", type=int, default=9002, help="HTTP/WebSocket portu")
    parser.add_argument("--headless", action="store_true", help="GUI olmadan çalıştır")
    args = parser.parse_args()

    if args.headless:
        run_headless(args.port)
    else:
        run_gui(args.port)


if __name__ == "__main__":
    main()
