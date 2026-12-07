#!/usr/bin/env python3
"""Make the app's icon files from the artwork in assets/:  python packaging/make_icons.py  (--check: change
nothing, exit 1 when a file is out of date).

macOS keeps its own artwork (assets/icon-mac.png): Apple's grid puts the tile at 100-924 on a 1024 canvas and the
system adds nothing. Windows adds nothing either, but there the apps around us (Claude, PdfCraft, most others) fill
the whole square, so an icon with a margin looks small on the taskbar. Here the tile is cut out of the artwork and
fills the canvas edge to edge; each size is made on its own from the 1024 master, the small ones sharpened a
little, and each gets a thin edge a shade lighter than the tile, so the dark navy tile still shows on the dark
taskbar. Every image in an .ico is a plain 32-bit bitmap: System.Drawing.Icon, which pywebview uses on Windows,
refuses PNG-compressed ones and the window never opened. The page's logo (app/logo.png) and the Dock's when the
app runs from source (app/logo-mac.png) are the artwork made smaller.
"""
import io, os, sys
from PIL import Image, ImageChops, ImageFilter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SIZES = (16, 20, 24, 30, 32, 36, 40, 48, 64, 96, 256)
# artwork -> (Windows master, .ico the app and the exe use)
# the app icons people pick from (Settings, Appearance)
ICON_NAMES = ("", "plane", "prism", "ribbon", "sky", "noir", "ragdoll", "painted", "ginger")
ICONS = {f"assets/icon{'-' + k if k else ''}.png":
         (f"assets/icon{'-' + k if k else ''}-win.png", f"app/logo{'-' + k if k else ''}.ico")
         for k in ICON_NAMES}
# PNG the app's page or the Dock shows -> (artwork, size)
PAGE = {**{f"app/logo{'-' + k if k else ''}.png": (f"assets/icon{'-' + k if k else ''}.png", 256) for k in ICON_NAMES},
        **{f"app/logo{'-' + k if k else ''}-mac.png": (f"assets/icon{'-' + k if k else ''}-mac.png", 512) for k in ICON_NAMES}}


def master(src):
    """The artwork's tile, cut out and stretched to the full 1024 square (the soft halo outside it is left off)."""
    im = Image.open(os.path.join(ROOT, src)).convert("RGBA")
    box = im.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()
    return im.crop(box).convert("RGBa").resize((1024, 1024), Image.LANCZOS).convert("RGBA")


def edge(im):
    """A 1px line just inside the tile's outline: lighter on dark tiles, darker on light tiles."""
    a = im.getchannel("A")
    ring = ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(3)))
    # check edge brightness near top-center inside the tile
    px = im.getpixel((im.width // 2, max(1, im.height // 12)))
    lum = (px[0] + px[1] + px[2]) / 3
    tint = (130, 165, 240, 0) if lum < 128 else (80, 90, 115, 0)
    overlay = Image.new("RGBA", im.size, tint)
    overlay.putalpha(ring.point(lambda v: v * 40 // 255))
    return Image.alpha_composite(im, overlay)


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
    for out, (src, n) in PAGE.items():
        im = Image.open(os.path.join(ROOT, src)).convert("RGBa").resize((n, n), Image.LANCZOS).convert("RGBA")
        yield out, png(im)


def main(check=False):
    stale = []
    for rel, data in files():
        path = os.path.join(ROOT, rel)
        old = None
        if os.path.exists(path):
            with open(path, "rb") as f:
                old = f.read()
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
