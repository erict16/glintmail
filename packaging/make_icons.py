#!/usr/bin/env python3
"""Make the Windows app icons from the artwork in assets/:  python packaging/make_icons.py  (--check: change
nothing, exit 1 when a file is out of date).

macOS keeps its own files (assets/icon-mac.png and the rest): Apple's grid puts the tile at 100-924 on a 1024
canvas and the system adds nothing. Windows adds nothing either, but there the apps around us (Claude, PdfCraft,
most others) fill the whole square, so an icon with a margin looks small on the taskbar. Here the tile is cut out
of the artwork and fills the canvas edge to edge; each size is made on its own from the 1024 master, the small
ones sharpened a little, and each gets a thin edge a shade darker than the tile, so the cream tile still shows on
the light taskbar. Every image in an .ico is a plain 32-bit bitmap: System.Drawing.Icon, which pywebview uses on
Windows, refuses PNG-compressed ones and the window never opened.
"""
import io, os, sys
from PIL import Image, ImageChops, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SIZES = (16, 20, 24, 30, 32, 36, 40, 48, 64, 96, 256)
# artwork -> (Windows master, .ico the app and the exe use)
# the app icons people pick from (Settings, Appearance): Classic, Painted and the two cats (#88)
ICONS = {"assets/icon.png": ("assets/icon-win.png", "app/logo.ico"),
         "assets/icon-painted.png": ("assets/icon-painted-win.png", "app/logo-painted.ico"),
         "assets/icon-ginger.png": ("assets/icon-ginger-win.png", "app/logo-ginger.ico"),
         "assets/icon-grey.png": ("assets/icon-grey-win.png", "app/logo-grey.ico")}


def master(src):
    """The artwork's tile, cut out and stretched to the full 1024 square (the soft halo outside it is left off)."""
    im = Image.open(os.path.join(ROOT, src)).convert("RGBA")
    box = im.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()
    return im.crop(box).convert("RGBa").resize((1024, 1024), Image.LANCZOS).convert("RGBA")


def edge(im):
    """A 1px line just inside the tile's outline, a shade darker than the tile."""
    a = im.getchannel("A")
    ring = ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(3)))
    dark = Image.new("RGBA", im.size, (110, 90, 70, 0))
    dark.putalpha(ring.point(lambda v: v * 40 // 255))
    return Image.alpha_composite(im, dark)


def sized(big, n):
    im = big.convert("RGBa").resize((n, n), Image.LANCZOS).convert("RGBA")
    if n <= 48:
        a = im.getchannel("A")
        im = im.convert("RGB").filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=0)).convert("RGBA")
        im.putalpha(a)
    return edge(im) if n <= 64 else im


def ico(images):
    out = io.BytesIO()
    images[-1].save(out, format="ICO", sizes=[i.size for i in images], append_images=images[:-1], bitmap_format="bmp")
    return out.getvalue()


def png(im):
    out = io.BytesIO()
    im.save(out, format="PNG", optimize=True)
    return out.getvalue()


def files():
    for src, (win, icon) in ICONS.items():
        big = master(src)
        yield win, png(big)
        yield icon, ico([sized(big, n) for n in SIZES])


def main(check=False):
    stale = []
    for rel, data in files():
        path = os.path.join(ROOT, rel)
        old = open(path, "rb").read() if os.path.exists(path) else None
        if old == data:
            continue
        stale.append(rel)
        if not check:
            with open(path, "wb") as f:
                f.write(data)
            print("wrote", rel)
    if check and stale:
        print("out of date (run python packaging/make_icons.py):", ", ".join(stale))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(check="--check" in sys.argv))
