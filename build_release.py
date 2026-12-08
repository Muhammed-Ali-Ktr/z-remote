"""Assemble GitHub Release assets from the built Windows executables."""

from hashlib import file_digest
from pathlib import Path
from shutil import copyfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent


def main() -> None:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    dist = ROOT / "dist"
    installer = dist / "Z-Remote-Kurulum.exe"
    executable = dist / "z-remote.exe"
    license_file = ROOT / "LICENSE"
    notice_file = ROOT / "NOTICE"
    for source in (installer, executable, license_file, notice_file):
        if not source.is_file():
            raise FileNotFoundError(source)

    prefix = f"Z-Remote-{version}-Windows-x64"
    setup = dist / f"{prefix}-Setup.exe"
    portable = dist / f"{prefix}-Portable.zip"
    copyfile(installer, setup)
    with ZipFile(portable, "w", compression=ZIP_DEFLATED) as archive:
        archive.write(executable, executable.name)
        archive.write(license_file, license_file.name)
        archive.write(notice_file, notice_file.name)

    checksums = []
    for artifact in (setup, portable):
        with artifact.open("rb") as stream:
            digest = file_digest(stream, "sha256").hexdigest()
        checksums.append(f"{digest}  {artifact.name}")
    (dist / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
