# Z-Remote

<img src="web/icon-192.png" alt="Z-Remote logo" width="96" height="96">

Turn your phone or mobile browser into a remote control for a Windows PC on the same local network. [Türkçe](README.tr.md)

Version 1.1.0

Developed by Muhammet Ali Kıtır at [Zift Studio](https://ziftstudio.site/). [Developer portfolio](https://muhammetalikitir.com/)

## Features

- Pair using a QR code or a six-digit PIN, view connected devices, revoke access, and pause remote input from Windows.
- Hold to drag, type live or send a draft, and browse photos and slides from Media.
- Experimental Z Mic requires the 1.1 Flutter app and VB-CABLE on Windows. Choose CABLE Output in your call app. Audio travels unencrypted over the local network. Use only trusted networks. Sharing stops when the app goes into the background.
- Move the Windows pointer, click, scroll with two fingers, and drag from the touchpad. Send Unicode text and keyboard shortcuts.
- Control playback, Windows volume, slides, and system lock or sleep. VLC and OBS presets send shortcuts to the active window. Add custom remotes as JSON files.
- Keep a list of computers on the phone and check their reachability. Consume the same control interface in a browser or in the Flutter app.

## Install on Windows

Download the installer or portable ZIP from [GitHub Releases](https://github.com/Muhammed-Ali-Ktr/z-remote/releases) and verify it against `SHA256SUMS.txt`. Run the installer and open **Z-Remote** from Start, or extract the portable ZIP and run `z-remote.exe`.

The setup installs for the current Windows user. You can remove it from **Settings → Apps → Installed apps**. Close any running portable copy from the system tray before opening the installed copy.

The Windows package is built for x64-compatible Windows. Windows may ask you to allow access on private networks. The server listens on TCP port 9002 by default. No account or Internet connection is needed during normal use.

## Connect a phone

1. Connect the PC and phone to the same trusted network and open **Genel Bakış** in Z-Remote on Windows.
2. In the mobile app, tap **Ekle** and scan the QR code. You can also enter the displayed address and PIN. Scanning with the phone's camera opens the browser interface.
3. Tap the computer, then use the touchpad or select a control mode at the bottom of the screen.

A PIN lasts five minutes. A temporary connection loss is retried automatically. If the desktop server restarts or you revoke a device, pair again with the current PIN. Use **Kumandalar** in the Windows app to open the custom remote folder.

The local connection uses HTTP and WebSocket. PIN pairing authorizes devices, and transport is unencrypted. Keep the server on trusted private networks and avoid exposing port 9002 to the Internet. Pointer visibility in remote desktop and screen-sharing sessions depends on the viewer's cursor capture.

## Screenshots

Screenshots for the Windows dashboard, mobile home screen, and mobile touchpad will be added here.

## Build and run

The Windows app uses Python, aiohttp, Tkinter, pystray, pynput and Windows Core Audio. The control screen uses HTML, CSS and JavaScript. The mobile shell uses Flutter and WebView.

On Windows, use x64 Python 3.14 with Tcl/Tk enabled. Run these commands from the project root.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-build.txt
.\.venv\Scripts\python.exe main.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe build_exe.py
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" .\z-remote.iss
.\.venv\Scripts\python.exe build_release.py
```

Install [Inno Setup 6](https://jrsoftware.org/isinfo.php) before building the installer and adjust the compiler path if needed. The final command creates the versioned setup EXE, portable ZIP and `SHA256SUMS.txt` in `dist/`. Windows binaries built by these commands are unsigned.

For Android and iOS, use Flutter 3.50.1 and see the [mobile build guide](mobile/README.md). Android `flutter build apk --debug` produces a local test APK. Publish Android builds signed with a distribution key and iOS builds signed through Xcode on macOS. Signing credentials and local test APKs stay out of the public repository.

## Contribute and release

See the [contribution guide](CONTRIBUTING.md), [release checklist](RELEASE_TEST_CHECKLIST.md), [changelog](CHANGELOG.md) and [security policy](SECURITY.md).

Z-Remote is available under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for project attribution. Third-party dependencies retain their own licenses.
