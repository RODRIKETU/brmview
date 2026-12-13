#!/usr/bin/env python3
"""Generate the BRM View icons and logos from res/brm/logo-brm*.png.

Run from the repository root: python3 res/brm/gen_brand.py
"""
from PIL import Image, ImageDraw

SRC = "res/brm/logo-brm.png"
SRC_LIGHT = "res/brm/logo-brm-light.png"
SYMBOL_MAX_X = 455  # the round symbol sits left of the "BRM" letters


def trim(img):
    return img.crop(img.getchannel("A").point(lambda a: 255 if a > 32 else 0).getbbox())


def symbol():
    img = Image.open(SRC).convert("RGBA")
    return trim(img.crop((0, 0, SYMBOL_MAX_X, img.height)))


def square(sym, size, pad=0.06, bg=None, radius=0.0):
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    if bg:
        layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(layer).rounded_rectangle(
            (0, 0, size - 1, size - 1), radius=int(size * radius), fill=bg)
        canvas = layer
    inner = max(1, round(size * (1 - 2 * pad)))
    k = inner / max(sym.size)
    s = sym.resize((max(1, round(sym.width * k)), max(1, round(sym.height * k))), Image.LANCZOS)
    canvas.alpha_composite(s, ((size - s.width) // 2, (size - s.height) // 2))
    return canvas


def silhouette(img, color):
    out = Image.new("RGBA", img.size, color)
    out.putalpha(img.getchannel("A"))
    return out


def save_ico(sym, path, sizes):
    base = square(sym, 256)
    base.save(path, sizes=[(s, s) for s in sizes])


def main():
    sym = symbol()
    white = (255, 255, 255, 255)

    square(sym, 1024).save("res/icon.png")
    square(sym, 1024, pad=0.12, bg=white, radius=0.22).save("res/mac-icon.png")
    for name, size in (("32x32", 32), ("64x64", 64), ("128x128", 128), ("128x128@2x", 256)):
        square(sym, size).save(f"res/{name}.png")
    square(sym, 1024, pad=0.0).save("flutter/assets/icon.png")

    ico_sizes = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]
    save_ico(sym, "res/icon.ico", ico_sizes)
    save_ico(sym, "flutter/windows/runner/resources/app_icon.ico", ico_sizes)
    save_ico(sym, "res/tray-icon.ico", [32])

    silhouette(square(sym, 48, pad=0.04), (0, 0, 0, 255)).save("res/mac-tray-light-x2.png")
    silhouette(square(sym, 60, pad=0.1), white).save("res/mac-tray-dark-x2.png")

    icns = square(sym, 1024, pad=0.12, bg=white, radius=0.22)
    icns.save("flutter/macos/Runner/AppIcon.icns")

    dens = {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}
    for d, k in dens.items():
        base = f"flutter/android/app/src/main/res/mipmap-{d}"
        launcher = round(48 * k)
        square(sym, launcher, pad=0.08, bg=white, radius=0.2).save(f"{base}/ic_launcher.png")
        round_icon = square(sym, launcher, pad=0.12, bg=white, radius=0.5)
        round_icon.save(f"{base}/ic_launcher_round.png")
        square(sym, round(108 * k), pad=0.22).save(f"{base}/ic_launcher_foreground.png")
        silhouette(square(sym, round(24 * k), pad=0.04), white).save(f"{base}/ic_stat_logo.png")

    ios = "flutter/ios/Runner/Assets.xcassets/AppIcon.appiconset"
    for name, px in (("20x20@1x", 20), ("20x20@2x", 40), ("20x20@3x", 60),
                     ("29x29@1x", 29), ("29x29@2x", 58), ("29x29@3x", 87),
                     ("40x40@1x", 40), ("40x40@2x", 80), ("40x40@3x", 120),
                     ("60x60@2x", 120), ("60x60@3x", 180), ("76x76@1x", 76),
                     ("76x76@2x", 152), ("83.5x83.5@2x", 167), ("1024x1024@1x", 1024)):
        square(sym, px, pad=0.1, bg=white).convert("RGB").save(f"{ios}/Icon-App-{name}.png")

    for src, dst in ((SRC, "flutter/assets/logo_light.png"), (SRC_LIGHT, "flutter/assets/logo_dark.png")):
        logo = trim(Image.open(src).convert("RGBA"))
        logo.thumbnail((600, 120), Image.LANCZOS)
        logo.save(dst)


if __name__ == "__main__":
    main()
