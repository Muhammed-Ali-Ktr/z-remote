# Contributing

Follow the build steps in the [README](README.md). Keep project interfaces in Turkish and user-facing repository documentation in English. Describe the problem and how you verified the change.

The source logo is `assets/zremote-logo.png`. Run `python generate_icons.py` to refresh the Windows, web, Android and iOS icons together.

Run the Python test suite on Windows. For web control changes, run `node --check web/app.js` and check the touchpad, drag cancellation, scrolling, keyboard, media and volume on a phone. For mobile changes, run `flutter analyze` and `flutter test` inside `mobile`. Check the dashboard at its minimum and a larger window size when changing its layout.

## Preparing a release

1. Follow semantic versioning. Update `VERSION`, the version and build number in `mobile/pubspec.yaml`, and the changelog. The server and installer read `VERSION`.
2. Build both Windows binaries from a clean checkout. Test setup, launch from Start, and uninstall. Check a real phone on the same network, including recovery after Wi-Fi loss and fresh pairing after a server restart.
3. Build signed mobile artifacts only for the channels that will distribute them. Keep signing keys, credentials, machine-specific settings and generated files outside version control.
4. Review staged files before committing. Set the executable bit on the Android wrapper with `git update-index --chmod=+x mobile/android/gradlew` after staging it. Run `python build_release.py` after building the installer to create the versioned Windows assets and checksum file. See the [GitHub publication guide](docs/publication/github.md).
