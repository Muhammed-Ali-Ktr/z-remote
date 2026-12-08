"""Z-Remote yerel Windows yönetim paneli ve sistem tepsisi."""

from __future__ import annotations

import json
import os
import platform
import queue
import socket
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk
from typing import Callable
from urllib import request

import pystray
import qrcode
from PIL import Image, ImageTk

from server import get_exe_dir, get_resource_path
from server.app import RemoteServer
from server.remotes_loader import load_remotes

BG = "#f6f5fb"
WHITE = "#ffffff"
INK = "#201c30"
MUTED = "#625d73"
BORDER = "#dedbe9"
PURPLE = "#6235cd"
LAVENDER = "#eee8fd"
GREEN = "#187747"
PAGES = {
    "Genel Bakış": ("home", "Sunucunuzu, bağlantılarınızı ve eşleştirme bilgilerinizi yönetin."),
    "Cihazlar": ("devices", "Bu oturumda bilgisayarınıza bağlanan cihazları görüntüleyin."),
    "Kumandalar": ("grid", "Telefonunuzda kullanabileceğiniz kumandalar ve denetimler."),
    "İzinler": ("shield", "Eşleşmiş cihazların erişimini ve güç komutlarını yönetin."),
    "Ağ ve Bağlantı": ("wifi", "Telefon bağlantısı için kullanılan adres ve sunucu bilgileri."),
    "Ayarlar": ("settings", "Windows başlangıcı ve sistem tepsisi tercihleri."),
}

# Segoe MDL2 Assets is included with Windows 10 and later.
GLYPHS = {
    "home": "\ue80f", "devices": "\ue7f4", "grid": "\ue80a", "shield": "\ue72e",
    "wifi": "\ue701", "settings": "\ue713", "link": "\ue71b", "monitor": "\ue7f8",
    "clock": "\ue823", "copy": "\ue8c8", "refresh": "\ue72c", "pause": "\ue769",
    "play": "\ue768", "check": "\ue73e", "phone": "\ue8ea", "arrow": "\ue72a",
    "folder": "\ue838", "flash": "\ue945", "keyboard": "\ue765", "info": "\ue946",
}


def create_tray_icon_image(size=64):
    with Image.open(get_resource_path("web", "icon-192.png")) as logo:
        return logo.resize((size, size), Image.Resampling.LANCZOS)


def rounded_surface(parent, fill, outline, radius, padding):
    """Return an auto-sizing frame with a rounded, non-interactive backdrop."""
    shell = tk.Frame(parent, bg=parent["bg"])
    paint = tk.Canvas(shell, highlightthickness=0, bd=0, bg=parent["bg"])
    paint.place(relwidth=1, relheight=1)
    inner = tk.Frame(shell, bg=fill)
    inner.pack(fill="both", expand=True, padx=padding, pady=padding)

    def resize(event):
        right, bottom = event.width - 1, event.height - 1
        r = min(radius, right // 2, bottom // 2)
        points = [r, 0, right-r, 0, right, 0, right, r, right, bottom-r,
                  right, bottom, right-r, bottom, r, bottom, 0, bottom, 0, bottom-r, 0, r, 0, 0]
        paint.delete("surface")
        paint.create_polygon(points, smooth=True, fill=fill, outline=outline, tags="surface")
    paint.bind("<Configure>", resize)
    return shell, inner


def label(parent, text="", size=10, *, bold=False, color=INK, side=None, wrap=0):
    widget = tk.Label(parent, text=text, font=("Segoe UI", size, "bold" if bold else "normal"),
                      fg=color, bg=parent["bg"], anchor="w", justify="left", wraplength=wrap, bd=0)
    widget.pack(side=side or "top", anchor="w", fill=None if side else "x", pady=2)
    return widget


def glyph(parent, name, color=PURPLE, size=14, side="left"):
    widget = tk.Label(parent, text=GLYPHS[name], bg=parent["bg"], fg=color,
                      font=("Segoe MDL2 Assets", size), bd=0)
    widget.pack(side=side, padx=(0, 9))
    return widget


def action(parent, text, callback, *, compact=False, primary=False, side=None):
    btn = tk.Button(parent, text=text, command=callback, font=("Segoe UI", 9),
                    bg=PURPLE if primary else LAVENDER, fg=WHITE if primary else PURPLE,
                    activebackground="#ddd2fc", activeforeground=INK, bd=0, relief="flat",
                    padx=12, pady=5, anchor="center" if compact else "w", cursor="hand2")
    btn.pack(side=side or "top", fill=None if compact or side else "x", anchor="w", pady=3)
    return btn


def row(parent):
    frame = tk.Frame(parent, bg=parent["bg"])
    frame.pack(fill="x", pady=2)
    return frame


class DesktopTrayApp:
    def __init__(self, server: RemoteServer, on_quit: Callable[[], None],
                 show_requested: Callable[[], bool] | None = None):
        self.server = server
        self.on_quit = on_quit
        self._show_requested = show_requested
        self._events = queue.Queue()
        self.root = tk.Tk()
        self.root.title("Z-Remote")
        self.root.configure(bg=BG)
        self.root.geometry("1160x760")
        self.root.minsize(640, 460)
        self.root.protocol("WM_DELETE_WINDOW", self._hide_window)
        self.brand = ImageTk.PhotoImage(create_tray_icon_image(42))
        self.root.iconphoto(True, self.brand)
        self.page = "Genel Bakış"
        self.wide = True
        self.qr_key = None
        self.qr_photo = None
        self.pin_label = None
        self.nav = {}
        self._build_ui()
        self.tray = pystray.Icon("z-remote", create_tray_icon_image(), f"Z-Remote · {socket.gethostname()}",
            menu=pystray.Menu(
                pystray.MenuItem("Genel bakışı aç", lambda: self._events.put("show"), default=True),
                pystray.MenuItem("Yeni PIN / QR oluştur", lambda: self._events.put("regen_pin")),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Çıkış", lambda: self._events.put("quit"))))

    def _build_ui(self):
        self.sidebar = tk.Frame(self.root, width=194, bg=WHITE, padx=10, pady=18)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        brand = row(self.sidebar)
        tk.Label(brand, image=self.brand, bg=WHITE).pack(side="left", padx=(3, 9))
        label(brand, "Z-Remote", 17, bold=True, side="left")
        label(self.sidebar, "Bilgisayarınızı telefonunuzdan kontrol edin.", color=MUTED, wrap=165)
        tk.Frame(self.sidebar, height=14, bg=WHITE).pack()
        for name, (icon, _) in PAGES.items():
            # The icon and its label share the same focusable native button.
            btn = tk.Button(self.sidebar, text=name, command=lambda n=name: self.show(n),
                            bg=WHITE, fg=INK, bd=0, relief="flat", anchor="w",
                            font=("Segoe UI", 11), activebackground=LAVENDER,
                            padx=39, pady=9, cursor="hand2")
            btn.pack(fill="x", pady=2)
            mark = tk.Label(btn, text=GLYPHS[icon], font=("Segoe MDL2 Assets", 13), bg=WHITE, fg=INK,
                            cursor="hand2", bd=0)
            mark.place(x=10, rely=.5, anchor="w")
            mark.bind("<Button-1>", lambda _, b=btn: b.invoke())
            self.nav[name] = (btn, mark)
        self.footer = tk.Label(self.sidebar, anchor="w", font=("Segoe UI", 9, "bold"), bg=WHITE, fg=GREEN)
        self.footer.pack(side="bottom", fill="x", padx=4)
        tk.Frame(self.root, width=1, bg=BORDER).pack(side="left", fill="y")
        scroll = ttk.Scrollbar(self.root)
        scroll.pack(side="right", fill="y")
        self.canvas = tk.Canvas(self.root, bg=BG, bd=0, highlightthickness=0, yscrollcommand=scroll.set)
        self.canvas.pack(side="right", fill="both", expand=True)
        scroll.configure(command=self.canvas.yview)
        self.body = tk.Frame(self.canvas, bg=BG, padx=16, pady=14)
        window = self.canvas.create_window(0, 0, anchor="nw", window=self.body)
        self.body.bind("<Configure>", lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        def resize(event):
            self.canvas.itemconfigure(window, width=event.width)
            wide = event.width >= 775
            if self.wide != wide:
                self.wide = wide
                self.show(self.page, keep_scroll=True)

        self.canvas.bind("<Configure>", resize)
        self.root.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(-int(e.delta / 120), "units"))
        self.show(self.page)

    def card(self, r, c=0, *, full=False, title=None, icon=None):
        shell, panel = rounded_surface(self.grid, WHITE, BORDER, 14, 13)
        if not self.wide:
            r, c = r * 2 + c, 0
        shell.grid(row=r, column=c, columnspan=2 if full and self.wide else 1,
                   sticky="nsew", padx=4, pady=5)
        if title:
            heading = row(panel)
            glyph(heading, icon)
            label(heading, title, 13, bold=True, side="left")
        return panel

    def show(self, page, keep_scroll=False):
        position = self.canvas.yview()[0] if keep_scroll else 0
        self.page = page
        self.pin_label = None
        for child in self.body.winfo_children():
            child.destroy()
        for name, (button, mark) in self.nav.items():
            bg, fg = (LAVENDER, PURPLE) if name == page else (WHITE, INK)
            button.configure(bg=bg, fg=fg)
            mark.configure(bg=bg, fg=fg)
        label(self.body, page, 24, bold=True)
        label(self.body, PAGES[page][1], color=MUTED, wrap=480)
        self.grid = tk.Frame(self.body, bg=BG)
        self.grid.pack(fill="x", pady=(8, 0))
        self.grid.columnconfigure(0, weight=1, uniform="panels")
        if self.wide:
            self.grid.columnconfigure(1, weight=1, uniform="panels")
        self.running = self.server._bound_port is not None
        self.status = ("Duraklatıldı" if self.server.paused else "Çalışıyor") if self.running else "Başlatılamadı"
        self.footer.configure(text="●  Sunucu " + self.status.lower(), fg=GREEN if self.running and not self.server.paused else MUTED)
        self.address = f"{self.server.host_ip}:{self.server.bound_port}"
        if page == "Genel Bakış":
            self.overview()
        elif page == "Cihazlar":
            self.list_devices(self.card(0, full=True, title="Bu oturumdaki cihazlar", icon="devices"))
        elif page == "Kumandalar":
            self.remotes()
        elif page == "İzinler":
            permissions = self.card(0, full=True, title="Güç işlemleri", icon="shield")
            label(permissions, "Eşleşmiş cihazların Windows'u kilitlemesine veya uykuya almasına izin ver.", wrap=365)
            action(permissions, "İzin açık · kapat" if self.server.allow_power else "İzin kapalı · aç", self.toggle_power, compact=True)
            self.list_devices(self.card(1, full=True, title="Cihaz erişimi", icon="phone"), manage=True)
        elif page == "Ağ ve Bağlantı":
            network = self.card(0, full=True, title="Yerel ağ", icon="wifi")
            self.connection_rows(network)
            action(network, "Sunucu bağlantısını sına", self.diagnose, compact=True)
        else:
            settings = self.card(0, full=True, title="Uygulama tercihleri", icon="settings")
            self.startup_switch(settings)
            label(settings, "Pencereyi kapattığınızda Z-Remote sistem tepsisinde çalışır.", color=MUTED, wrap=370)
            action(settings, "Sistem tepsisine küçült", self._hide_window, compact=True)
        self.canvas.yview_moveto(position)

    def overview(self):
        state = self.card(0, full=True)
        line = row(state)
        state_color = GREEN if self.running and not self.server.paused else MUTED
        lamp = tk.Canvas(line, width=36, height=36, bg=WHITE, highlightthickness=0)
        lamp.pack(side="left", padx=(0, 12))
        lamp.create_oval(1, 1, 35, 35, fill=state_color, outline="")
        lamp.create_text(18, 18, text=GLYPHS["check" if self.running and not self.server.paused else "pause"],
                         font=("Segoe MDL2 Assets", 14), fill=WHITE)
        text = tk.Frame(line, bg=WHITE)
        text.pack(side="left")
        label(text, "Sunucu durumu", 9, color=MUTED)
        label(text, self.status, 14, bold=True)
        if self.running:
            action(line, "Kontrolü sürdür" if self.server.paused else "Uzaktan kontrolü duraklat",
                   self.toggle_pause, compact=True, side="right")

        pairing = self.card(1, title="Telefon Bağla", icon="link")
        if self.running:
            label(pairing, "Telefon kameranızla QR kodu okutun veya yerel adresten PIN ile bağlanın.",
                  color=MUTED, wrap=305)
            pair_row = row(pairing)
            self.qr_label = tk.Label(pair_row, bg=WHITE, bd=0)
            self.qr_label.pack(side="left")
            details = tk.Frame(pair_row, bg=WHITE)
            details.pack(side="left", padx=(8, 0))
            label(details, "PIN kodu", 9, color=MUTED)
            self.pin_label = label(details, "", 15, bold=True)
            self.pin_time = label(details, "", 9, color=MUTED)
            action(details, "PIN’i kopyala", lambda: self.copy(self.server.auth.pairing_snapshot()[0]), compact=True)
            action(details, "Yeni PIN / QR", self._regenerate_pin, compact=True)
            self._refresh_qr()
        else:
            label(pairing, "Sunucu başlatıldığında eşleştirme bilgileri burada görünür.", wrap=300)
        pc = self.card(1, 1, title="Bu Bilgisayar", icon="monitor")
        computer = row(pc)
        drawing = tk.Canvas(computer, width=68, height=49, bg=WHITE, highlightthickness=0)
        drawing.pack(side="left", padx=(0, 10))
        drawing.create_rectangle(7, 5, 61, 38, fill=INK, outline=INK)
        drawing.create_rectangle(10, 8, 58, 35, fill="#d7c7ff", outline="")
        drawing.create_polygon(10, 35, 30, 20, 40, 26, 58, 11, 58, 35, fill="#9a78ec", outline="")
        drawing.create_polygon(7, 38, 61, 38, 67, 44, 1, 44, fill="#8d899c", outline="")
        name = tk.Frame(computer, bg=WHITE)
        name.pack(side="left")
        label(name, socket.gethostname(), 13, bold=True)
        label(name, platform.system() + " " + platform.release(), 9, color=MUTED)
        self.connection_rows(pc)
        self.startup_switch(pc)
        devices = self.card(2, title="Bağlı Cihazlar", icon="devices")
        self.list_devices(devices, active=True)
        action(devices, "Tüm cihazları gör  →", lambda: self.show("Cihazlar"), compact=True)
        quick = self.card(2, 1, title="Hızlı İşlemler", icon="flash")
        action(quick, "Telefon bağla   →", self.pair_help)
        action(quick, "Kumandaları yönet   →", lambda: self.show("Kumandalar"))
        action(quick, "Ağ sorunlarını tanıla   →", self.diagnose)
        if self.wide:
            guide = self.card(3, full=True)
            content = row(guide)
            glyph(content, "keyboard", PURPLE, 23)
            action(content, "Kumandaları keşfet   →", lambda: self.show("Kumandalar"),
                   compact=True, side="right")
            label(content, "Telefonla kontrol", 12, bold=True)
            label(content, "Bir parmakla imleci hareket ettirin, iki parmakla kaydırın.", 9, color=MUTED)

    def pair_help(self):
        if not self.running:
            messagebox.showwarning("Telefon bağla", "Sunucu çalışmıyor.", parent=self.root)
            return
        self.canvas.yview_moveto(0)
        self.copy("http://" + self.address)
        messagebox.showinfo("Telefon bağla", f"Yerel adres kopyalandı. Telefonu aynı ağa bağlayıp "
                            f"tarayıcıdan {self.address} adresini açın ve ekrandaki PIN kodunu girin.",
                            parent=self.root)

    def connection_rows(self, panel):
        self.separator(panel)
        address = row(panel)
        action(address, "Kopyala", lambda: self.copy("http://" + self.address), compact=True, side="right")
        label(address, "Yerel adres", 9, color=MUTED)
        label(address, self.address, 10, bold=True)
        label(panel, "Bağlantı güvenliği   ·   HTTP (şifrelenmemiş)", 9, color=MUTED)

    @staticmethod
    def separator(panel):
        tk.Frame(panel, height=1, bg=BORDER).pack(fill="x", pady=5)

    def startup_switch(self, panel):
        if sys.platform == "win32":
            enabled = self.autostart()
            action(panel, "Windows ile başlat   ·   " + ("Açık" if enabled else "Kapalı"),
                   lambda: self.autostart(True), compact=True)

    def remotes(self):
        tools = self.card(0, full=True)
        bar = row(tools)
        action(bar, "Özel kumanda klasörünü aç", self.open_remotes_folder, compact=True, side="left")
        action(bar, "Listeyi yenile", lambda: self.show(self.page), compact=True, side="right")
        for i, remote in enumerate(load_remotes()):
            panel = self.card(1 + i // 2, i % 2, title=remote["title"], icon="grid")
            label(panel, "  ·  ".join(item["label"] for item in remote["items"]), color=MUTED, wrap=295)

    def open_remotes_folder(self):
        path = get_exe_dir() / "remotes"
        try:
            path.mkdir(exist_ok=True)
            os.startfile(path)
        except OSError as exc:
            messagebox.showerror("Kumanda klasörü", str(exc), parent=self.root)

    def autostart(self, toggle=False):
        import winreg
        try:
            access = winreg.KEY_QUERY_VALUE | (winreg.KEY_SET_VALUE if toggle else 0)
            with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run",
                                    access=access) as key:
                try:
                    winreg.QueryValueEx(key, "Z-Remote")
                    enabled = True
                except FileNotFoundError:
                    enabled = False
                if not toggle:
                    return enabled
                if enabled:
                    winreg.DeleteValue(key, "Z-Remote")
                else:
                    args = [sys.executable]
                    if not getattr(sys, "frozen", False):
                        args.append(str(Path(__file__).resolve().parents[1] / "main.py"))
                    winreg.SetValueEx(key, "Z-Remote", 0, winreg.REG_SZ, subprocess.list2cmdline(args))
            self.show(self.page, keep_scroll=True)
        except OSError as exc:
            if toggle:
                messagebox.showerror("Windows ile başlat", str(exc), parent=self.root)
            return False

    def diagnose(self):
        try:
            with request.urlopen(f"http://127.0.0.1:{self.server.bound_port}/api/info", timeout=1) as response:
                info = json.load(response)
            if info.get("name") != socket.gethostname():
                raise ValueError
            messagebox.showinfo("Bağlantı testi", f"Yerel sunucu yanıt verdi.\n{self.address}", parent=self.root)
        except (OSError, ValueError):
            messagebox.showerror("Bağlantı testi", "Z-Remote sunucusuna ulaşılamadı.", parent=self.root)

    def copy(self, text):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def list_devices(self, panel, *, active=False, manage=False):
        rows = [(token, data) for token, data in self.server.devices.copy().items()
                if not active or data[2] == "Bağlı"]
        if not rows:
            label(panel, "Bağlı cihaz yok." if active else "Henüz eşleşmiş cihaz yok.", color=MUTED)
            return
        for token, (name, ip, seen) in rows:
            self.separator(panel)
            line = row(panel)
            glyph(line, "phone")
            label(line, name, bold=True, side="left")
            label(line, "● Bağlı" if seen == "Bağlı" else "Çevrimdışı", 9,
                  color=GREEN if seen == "Bağlı" else MUTED, side="right")
            label(panel, ip if seen == "Bağlı" else f"{ip}   ·   Son bağlantı {seen}", 9, color=MUTED)
            if manage:
                action(panel, "Erişimi kaldır", lambda t=token: self.server.disconnect(t), compact=True)

    def toggle_pause(self):
        self.server.set_paused(not self.server.paused)

    def toggle_power(self):
        self.server.allow_power = not self.server.allow_power
        self.show(self.page, keep_scroll=True)

    def _refresh_qr(self):
        if self.pin_label is None:
            return
        pin, remaining = self.server.auth.pairing_snapshot()
        key = (self.address, pin)
        if key != self.qr_key:
            qr = qrcode.QRCode(box_size=4, border=4)
            qr.add_data(f"http://{self.address}/?pin={pin}")
            self.qr_photo = ImageTk.PhotoImage(qr.make_image().get_image())
            self.qr_key = key
        self.qr_label.configure(image=self.qr_photo)
        self.pin_label.configure(text=" ".join(pin))
        self.pin_time.configure(text=f"Geçerlilik   {remaining // 60:02d}:{remaining % 60:02d}")

    def _regenerate_pin(self):
        self.server.auth.regenerate_pin()
        self._refresh_qr()

    def _hide_window(self):
        self.root.withdraw()

    def _show_window(self):
        self.show("Genel Bakış")
        self.root.deiconify()
        self.root.lift()

    def notify_clients_changed(self, count):
        self._events.put("clients")

    def _poll_events(self):
        refresh = False
        if self._show_requested and self._show_requested():
            self._show_window()
        try:
            while True:
                ev = self._events.get_nowait()
                if ev == "show":
                    self._show_window()
                elif ev == "regen_pin":
                    self._regenerate_pin()
                    self._show_window()
                elif ev == "clients":
                    refresh = True
                elif ev == "quit":
                    self._shutdown()
                    return
        except queue.Empty:
            pass
        if refresh:
            self.show(self.page, keep_scroll=True)
        elif self.root.state() != "withdrawn":
            self._refresh_qr()
        self.root.after(500, self._poll_events)

    def _shutdown(self):
        try:
            self.tray.stop()
        finally:
            self.on_quit()
            self.root.destroy()

    def run(self):
        self.tray.run_detached()
        self.root.after(500, self._poll_events)
        self.root.mainloop()
