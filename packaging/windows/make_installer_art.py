#!/usr/bin/env python3
"""The Windows installer's pictures (#128), in the app's own look: white and teal in light mode, #191919 and
teal in dark mode, the colours of app/style.css. Inno Setup shows 24-bit BMP files, so every corner is drawn on
the window's own colour (no box shows round it), at 4 times the size and then made smaller (smooth corners).

    python packaging/windows/make_installer_art.py

Run it again after a change to the icon, the colours or the words on the buttons, and commit what it makes
(packaging/windows/art/). Button words are drawn into the picture: Windows' dark style paints text on top of a
picture light grey, which can't be read on teal. Each picture comes at 1x and 2x; the installer takes 2x on a
screen set above 125%.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "art")
ICON = os.path.join(ROOT, "assets", "icon.png")
SS = 4                          # drawn this many times larger, then made smaller

# app/style.css, :root and the dark theme
THEMES = {
    "light": {"bg": "#ffffff", "card": "#f9f9f8", "line": "#ececeb", "line2": "#e2e2e0", "text": "#1d1d1f",
              "text3": "#a1a1a6", "accent": "#2f7671", "on": "#ffffff"},
    "dark": {"bg": "#191919", "card": "#222222", "line": "#2a2a2a", "line2": "#333333", "text": "#ececec",
             "text3": "#6f6f6f", "accent": "#3a8580", "on": "#ffffff"},
}
WORDS = {"en": {"install": "Install", "finish": "Done", "cancel": "Cancel"},
         "zh": {"install": "安装", "finish": "完成", "cancel": "取消"}}
FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def font(px, lang="en", bold=False):
    names = (["msyhbd.ttc", "msyh.ttc"] if bold else ["msyh.ttc"]) if lang == "zh" else \
            (["seguisb.ttf", "segoeuib.ttf"] if bold else ["segoeui.ttf"])
    for n in names:
        p = os.path.join(FONTS, n)
        if os.path.exists(p):
            return ImageFont.truetype(p, int(px))
    sys.exit("no font %s in %s: run this on Windows" % (names[0], FONTS))


class Pen:
    """Draws at k times the 1x size (k = 1 or 2), on a canvas SS times larger again."""
    def __init__(self, w, h, k, bg):
        self.w, self.h, self.k = w, h, k
        self.m = k * SS
        self.img = Image.new("RGBA", (w * self.m, h * self.m), bg)
        self.d = ImageDraw.Draw(self.img)

    def box(self, fill=None, outline=None, radius=9, width=1.0):
        m = self.m
        self.d.rounded_rectangle([0, 0, self.w * m - 1, self.h * m - 1], radius=radius * m, fill=fill,
                                 outline=outline, width=max(1, int(width * m)) if outline else 0)

    def text(self, s, f, fill, left=None):
        b = self.d.textbbox((0, 0), s, font=f)
        x = (self.w * self.m - (b[2] - b[0])) / 2 - b[0] if left is None else left * self.m - b[0]
        self.d.text((x, (self.h * self.m - (b[3] - b[1])) / 2 - b[1]), s, font=f, fill=fill)

    def done(self):
        return self.img.convert("RGB").resize((self.w * self.k, self.h * self.k), Image.LANCZOS)


def card(t, k, w=560, h=120):
    p = Pen(w, h, k, t["bg"])
    p.box(t["card"], t["line"], radius=10)
    return p.done()


def bar(t, k, color):
    p = Pen(560, 6, k, t["bg"])
    p.box(color, radius=3)
    return p.done()


def button(text, w, t, k, lang, primary):
    p = Pen(w, 34, k, t["bg"])
    if primary:
        p.box(t["accent"], radius=8)
    else:
        p.box(None, t["line2"], radius=8)
    p.text(text, font(14 * p.m, lang, bold=primary), t["on"] if primary else t["text"])
    return p.done()


def check(on, t, k, size=18):
    p = Pen(size, size, k, t["bg"])
    m = p.m
    if on:
        p.box(t["accent"], radius=5)
        p.d.line([(4.5 * m, 9.5 * m), (7.8 * m, 12.8 * m), (13.8 * m, 5.8 * m)], fill=t["on"], width=2 * m,
                 joint="curve")
    else:
        p.box(None, t["text3"], radius=5, width=1.5)
    return p.done()


def header(t, k):
    """The app icon and "Ragdoll Mail", as in the app's own header."""
    tile, gap, h = 28, 10, 32
    f = font(17 * k * SS, bold=True)
    b = ImageDraw.Draw(Image.new("RGB", (1, 1))).textbbox((0, 0), "Ragdoll Mail", font=f)
    w = tile + gap + (b[2] - b[0]) // (k * SS) + 4
    p = Pen(w, h, k, t["bg"])
    icon = Image.open(ICON).convert("RGBA")
    icon = icon.crop(icon.getbbox()).resize((tile * p.m, tile * p.m), Image.LANCZOS)
    p.img.alpha_composite(icon, (0, (h - tile) * p.m // 2))
    p.text("Ragdoll Mail", f, t["text"], left=tile + gap)
    return p.done()


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, t in THEMES.items():
        for k in (1, 2):
            tag = "@2x" if k == 2 else ""
            pics = {"header": header(t, k), "card": card(t, k), "bar": bar(t, k, t["accent"]),
                    "track": bar(t, k, t["line2"]), "check_on": check(True, t, k), "check_off": check(False, t, k)}
            for lang, w in WORDS.items():
                pics["btn_install_" + lang] = button(w["install"], 112, t, k, lang, True)
                pics["btn_finish_" + lang] = button(w["finish"], 112, t, k, lang, True)
                pics["btn_cancel_" + lang] = button(w["cancel"], 96, t, k, lang, False)
            for n, img in pics.items():
                img.save(os.path.join(OUT, "%s_%s%s.bmp" % (n, name, tag)))
        Image.new("RGB", (8, 8), t["bg"]).save(os.path.join(OUT, "bg_%s.bmp" % name))
    print("installer pictures in", OUT)


if __name__ == "__main__":
    main()
