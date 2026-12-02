"""Offline tests for the app icon and the Windows window without a title bar."""
import os, re, shutil, struct, sys, tempfile, threading, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ragdoll as R  # noqa: E402
import ragdoll_app as A  # noqa: E402
try:
    from PIL import Image as PIL      # only the build needs Pillow; without it these checks are skipped
except ImportError:
    PIL = None

ROOT = os.path.join(os.path.dirname(__file__), "..")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


class Icons(unittest.TestCase):
    def test_each_icon_has_its_files(self):
        for name, files in A.APP_ICONS.items():
            for f in files:
                self.assertTrue(os.path.exists(os.path.join(A.STATIC, f)), f)
        want = {"darwin": "logo-mac.png", "win32": "logo.ico"}.get(sys.platform, "logo.png")
        self.assertEqual(os.path.basename(A.app_icon_file("classic")), want)
        want = {"darwin": "logo-painted-mac.png", "win32": "logo-painted.ico"}.get(sys.platform, "logo-painted.png")
        self.assertEqual(os.path.basename(A.app_icon_file("painted")), want)
        self.assertEqual(A.app_icon_file("nonsense"), A.app_icon_file("classic"))

    @unittest.skipUnless(PIL, "needs Pillow")
    def test_mac_icon_on_apples_grid(self):
        with PIL.open(os.path.join(ROOT, "assets", "icon-mac.png")) as im:
            box = im.convert("RGBA").getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox()
        for got, want in zip(box, (100, 100, 924, 924)):
            self.assertLessEqual(abs(got - want), 2, box)

    def test_windows_icon_fills_the_square(self):
        """Windows adds no margin, and the apps around ours fill the square: an icon with an empty edge looks small (#129)."""
        with open(os.path.join(A.STATIC, "logo.ico"), "rb") as f:
            data = f.read()
        images = {}
        for i in range(struct.unpack_from("<H", data, 4)[0]):
            w, _h, _c, _r, _p, _bpp, _size, off = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
            images[w or 256] = off
        self.assertEqual(sorted(images), [16, 20, 24, 30, 32, 36, 40, 48, 64, 96, 256])
        for n in (32, 48, 256):
            off = images[n] + struct.unpack_from("<I", data, images[n])[0]     # past the bitmap header: BGRA rows
            rows = [[data[off + (y * n + x) * 4 + 3] > 200 for x in range(n)] for y in range(n)]
            xs = [x for row in rows for x, on in enumerate(row) if on]
            ys = [y for y, row in enumerate(rows) if any(row)]
            self.assertGreaterEqual((max(xs) - min(xs) + 1) / n, 0.98, n)
            self.assertGreaterEqual((max(ys) - min(ys) + 1) / n, 0.98, n)
        self.assertIn('else "app/logo.ico"', read("ragdoll-mail.spec"))

    @unittest.skipUnless(PIL, "needs Pillow")
    def test_icons_are_up_to_date(self):
        """app/logo.ico is what packaging/make_icons.py makes from assets/icon.png (within a step of rounding)."""
        sys.path.insert(0, os.path.join(ROOT, "packaging"))
        import make_icons
        for src, (_win, ico) in make_icons.ICONS.items():
            big = make_icons.master(src)
            for n in make_icons.SIZES:
                with PIL.open(os.path.join(ROOT, ico)) as im:
                    im.size = (n, n)
                    got = im.convert("RGBA").tobytes()
                want = make_icons.sized(big, n).tobytes()
                self.assertLessEqual(max(abs(a - b) for a, b in zip(got, want)), 3,
                                     "run python packaging/make_icons.py (%s, %d px)" % (ico, n))

    def test_the_picker_offers_every_icon(self):
        """Settings > Appearance > App icon: the page offers the icons the app has, and its logos follow the pick."""
        js, css = read("app", "app.js"), read("app", "style.css")
        for name, (page, _mac, _ico) in A.APP_ICONS.items():
            self.assertIn('["%s", "%s", "icon_%s"]' % (name, page, name), js)
        self.assertIn(".icon-pick", css)
        self.assertNotIn('src="logo.png"', js)          # every logo follows the pick (logoSrc)
        self.assertNotIn('src: "logo.png"', js)

    def test_the_pick_is_kept_and_checked(self):
        """The pick goes into the prefs and shows at once; anything that is not an icon the app has is left out."""
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, True)
        b = A.Backend.__new__(A.Backend)
        b.demo, b.preflock = False, threading.Lock()
        shown = []
        with mock.patch.dict(A.R.CFG.d, {"data_dir": home}), mock.patch.object(A, "set_app_icon", shown.append):
            self.assertEqual(b.api_prefs({"icon": "painted"}).get("icon"), "painted")
            self.assertEqual(b.api_prefs({"icon": "../evil"}).get("icon"), "painted")
            self.assertEqual(b.api_prefs({"icon": 5}).get("icon"), "painted")
            self.assertEqual(b.api_prefs({"icon": "classic"}).get("icon"), "classic")
        self.assertEqual(shown, ["painted", "classic"])

    def test_icon_images_are_plain_bitmaps(self):
        """System.Drawing.Icon — what pywebview uses on Windows — refuses an .ico whose images are
        PNG-compressed ("Argument 'picture' must be a picture that can be used as a Icon"), and the
        app then died before its window opened. Every image in a Windows .ico is a plain bitmap."""
        for kind, (_page, _mac, ico) in A.APP_ICONS.items():
            with open(os.path.join(A.STATIC, ico), "rb") as f:
                data = f.read()
            count = struct.unpack_from("<H", data, 4)[0]
            self.assertTrue(count, ico)
            sizes = []
            for i in range(count):
                w, h, _c, _r, _p, bpp, _size, off = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
                sizes.append(w or 256)
                self.assertEqual(bpp, 32, "%s %sx%s" % (ico, w or 256, h or 256))
                self.assertNotEqual(data[off:off + 4], b"\x89PNG",
                                    "%s: the %sx%s image is PNG-compressed" % (ico, w or 256, h or 256))
            self.assertIn(16, sizes, kind)      # the size of a title bar and of the taskbar
            self.assertIn(256, sizes, kind)     # the size Windows asks for a large view

    def test_windows_window_sets_its_own_icon(self):
        """On Windows the app sets the window's icon itself (LoadImage/SendMessage), so a file
        pywebview would refuse can never stop the window from opening."""
        src = read("ragdoll_app.py")
        self.assertIn('icon=None if sys.platform == "win32" else app_icon_file())', src)
        self.assertIn("set_app_icon()", src)


class FilterMarks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = R.CFG
        cls.backend = A.Backend(demo=True)

    @classmethod
    def tearDownClass(cls):
        cls.backend.close()
        shutil.rmtree(A.R.CFG.home, ignore_errors=True)
        A.R.CFG = cls.cfg

    def test_filter_marks(self):
        subj = lambda **f: {r["subject"] for r in self.backend.api_list({"folder": "inbox", **f})["rows"]}
        self.assertEqual(subj(mentions=True), {"Meeting notes — Q4 planning"})
        self.assertEqual(subj(invite=True), {"Product training next Wednesday", "Weekly supplier sync"})
        self.assertTrue(subj(to_me=True))
        self.assertLessEqual(subj(to_me=True, mentions=True), subj(mentions=True))

    def test_menu_has_no_people(self):
        js = read("app", "app.js")
        body = js[js.index("function filterMenu()"):js.index('$("#filter-btn").innerHTML')]
        self.assertNotIn("senders", body)
        for k in ("to_me", "mentions", "invite"):
            self.assertIn('"%s"' % k, body)


class WindowsFrame(unittest.TestCase):
    def test_no_window_answers_plainly(self):
        hwnd = A.WINDOW.hwnd
        A.WINDOW.hwnd = 0
        try:
            self.assertEqual(A.win_do("state"), {"max": False, "frameless": False})
            self.assertEqual(A.win_do("close"), {"max": False, "frameless": False})
        finally:
            A.WINDOW.hwnd = hwnd

    def test_page_draws_the_buttons(self):
        html, js, css = read("app", "index.html"), read("app", "app.js"), read("app", "style.css")
        self.assertIn('id="win-ctl"', html)
        self.assertIn("async function winFrame()", js)
        for what in ('"min"', '"max"', '"close"', '"drag"'):
            self.assertIn(what, js)
        self.assertRegex(css, r"\.win-btn\.close:hover \{[^}]*#c42b1c")
        self.assertIn(".frameless .toolbar", css)

    def test_strings_in_every_language(self):
        src = read("app", "i18n.js")
        block = src[src.index("const MORE_H_WINDOW = {"):src.index("for (const [k, v] of Object.entries(MORE_H_WINDOW))")]
        langs = dict(re.findall(r'^  "([\w-]+)": \{(.*)\},?$', block, re.M))
        self.assertEqual(sorted(langs), sorted(["en", "zh-Hans", "zh-Hant", "ja", "ko", "es", "fr", "de"]))
        keys = {k: set(re.findall(r"(\w+): \"", v)) for k, v in langs.items()}
        for lang, ks in keys.items():
            self.assertEqual(ks, keys["en"], lang)
        self.assertEqual(keys["en"], {"win_min", "win_max", "win_restore", "win_close"})


if __name__ == "__main__":
    unittest.main()
