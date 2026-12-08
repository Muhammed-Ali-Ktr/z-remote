"""Generate platform icons from the Z-Remote brand artwork."""

import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
ANDROID_DENSITIES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}


def generate_icons() -> Path:
    with Image.open(ROOT / "assets/zremote-logo.png") as source:
        artwork = source.convert("RGBA")

    # Preserve the provided artwork while bringing the mark into the icon safe area.
    tile = Image.new("RGBA", (900, 900), "#101014")
    tile.alpha_composite(artwork.crop((182, 154, 1082, 1054)))
    mask = Image.new("L", tile.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 899, 899), radius=180, fill=255)
    rounded = tile.copy()
    rounded.putalpha(mask)

    for size in (192, 512):
        rounded.resize((size, size), Image.Resampling.LANCZOS).save(ROOT / f"web/icon-{size}.png")
    ico = ROOT / "assets/zremote.ico"
    rounded.resize((256, 256), Image.Resampling.LANCZOS).save(
        ico, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    )

    flutter_assets = ROOT / "mobile/assets"
    flutter_assets.mkdir(exist_ok=True)
    rounded.resize((192, 192), Image.Resampling.LANCZOS).save(flutter_assets / "zremote.png")

    android = ROOT / "mobile/android/app/src/main/res"
    for density, size in ANDROID_DENSITIES.items():
        rounded.resize((size, size), Image.Resampling.LANCZOS).save(
            android / f"mipmap-{density}/ic_launcher.png"
        )

    ios = ROOT / "mobile/ios/Runner/Assets.xcassets/AppIcon.appiconset"
    catalog = json.loads((ios / "Contents.json").read_text(encoding="utf-8"))
    opaque = tile.convert("RGB")
    for item in catalog["images"]:
        size = int(float(item["size"].split("x")[0]) * int(item["scale"].removesuffix("x")))
        opaque.resize((size, size), Image.Resampling.LANCZOS).save(ios / item["filename"])
    return ico


if __name__ == "__main__":
    generate_icons()
