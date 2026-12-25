# Z-Remote

<img src="web/icon-192.png" alt="Z-Remote logo" width="96" height="96">

Turn your phone or mobile browser into a remote control for a Windows PC on the same local network. [Türkçe](README.tr.md)

**Android 7.0+** · [Download signed APK](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/Z-Remote-1.2.0-Android.apk) · [SHA-256](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/Z-Remote-1.2.0-Android.apk.sha256)

**v1.2.0 · Windows x64** &nbsp; [Download installer](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/Z-Remote-1.2.0-Windows-x64-Setup.exe) · [Portable ZIP](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/Z-Remote-1.2.0-Windows-x64-Portable.zip) · [SHA-256](https://github.com/Muhammed-Ali-Ktr/z-remote/releases/download/v1.2.0/SHA256SUMS.txt)

**Try it now** · Open Z-Remote on Windows and scan the QR code with your phone camera. The touchpad, keyboard and media controls work in the browser without an account. **Z Mic** also requires the mobile app and VB-CABLE.

Touchpad | Keyboard | Media | Microphone
:---: | :---: | :---: | :---:
![Touchpad](docs/screenshots/touchpad.png) | ![Keyboard](docs/screenshots/keyboard.png) | ![Media](docs/screenshots/media.png) | ![Microphone](docs/screenshots/mic.png)

## Features in 1.2.0

- **Move a window.** Point at its title bar, then press and hold on the expanded touchpad and drag. You can also hold **Sol** with one finger and move another across the pad. Double-tap to maximize or restore. Scroll with two fingers.
- **Choose how to type.** In **Ayarlar → Klavye modu** or on the keyboard screen, choose **Anında yaz** for live typing or **Önce yaz, sonra gönder** to edit a draft before sending it. In live mode, keep the PC cursor at the end of the text and clear the phone field before changing targets.
- **Browse photos and slides.** The **Fotoğraf**, **Ses** and **Video** buttons open the Windows Pictures, Music and Videos folders. Focus the viewer or presentation on the PC and use the arrows on the corresponding row.
- **Use your phone as a microphone.** Z Mic stays on while you switch between remote tabs. On Android, start sharing in the app and allow notifications. Streaming continues when you lock the screen or swipe the app away. Tap **Durdur** in the notification or the microphone button in the app to stop. On iOS, keep the app in the foreground.

You can also control playback and Windows volume, use VLC and OBS shortcuts, lock or sleep the PC, and add custom JSON remotes. From Windows, view paired devices, revoke access or pause control.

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

## Z Mic setup (experimental)

Install the signed APK above on Android. For iOS, [build the app from source](mobile/README.md). Microphone streaming is unavailable in the browser.

If you installed the test APK, uninstall it first because the signing keys differ. This clears saved computers. Pair again by scanning the QR code after installation.

1. Install [VB-CABLE](https://vb-audio.com/Cable/) on Windows and restart the PC.
2. Pair from the mobile app, open **Mikrofon**, tap the microphone and approve sharing.
3. Select **CABLE Output** as the microphone in your call or recording app. Z-Remote sends audio to **CABLE Input**. Tap the microphone again to stop.

Audio travels unencrypted over the local network. Use a trusted private network and keep pairing QR codes and PINs out of screenshots.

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

Developed by Muhammet Ali Kıtır at [Zift Studio](https://ziftstudio.site/). [Developer portfolio](https://muhammetalikitir.com/)
