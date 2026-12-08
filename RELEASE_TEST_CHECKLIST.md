# Release test checklist

- [ ] Verify that the tag matches `VERSION` and the changelog.
- [ ] Run Python tests, JavaScript syntax checks, Flutter analysis and Flutter tests.
- [ ] Build the Windows setup and portable app, then run `python build_release.py`.
- [ ] Install on Windows, launch from Start, verify the local control page, test uninstall and launch from the extracted portable ZIP.
- [ ] On a phone, verify QR and PIN pairing, pointer movement, drag, keyboard, media, volume and recovery after temporary Wi-Fi loss.
- [ ] Verify the versioned Windows assets against `SHA256SUMS.txt`. Keep test APKs and signing credentials out of the public release.
- [ ] Review staged source files. Publish the setup EXE, portable ZIP and checksum file as Release assets.
