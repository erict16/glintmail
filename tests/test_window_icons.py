"""Offline tests for the app icon and the Windows window without a title bar."""
import os, re, shutil, struct, sys, tempfile, threading, unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail as R  # noqa: E402
import glintmail_app as A  # noqa: E402
try:
    from PIL import Image as PIL      # only the build needs Pillow; without it these checks are skipped
except ImportError:
    PIL = None

ROOT = os.path.join(os.path.dirname(__file__), "..")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


class Icons(unittest.TestCase):
    def test_every_icon_has_its_files(self):
        self.assertEqual(list(A.APP_ICONS), ["default", "classic"])
        for name, files in A.APP_ICONS.items():
            for f in files:
                self.assertTrue(os.path.exists(os.path.join(A.STATIC, f)), f)
            want = {"darwin": files[1], "win32": files[2]}.get(sys.platform, files[0])
            self.assertEqual(os.path.basename(A.app_icon_file(name)), want)

    def test_retired_choices_fall_back_to_default(self):
        with mock.patch.object(A.WINDOW, "backend") as backend:
            for old in ("plane", "ginger", "ribbon", "painted"):
                backend.prefs.return_value = {"icon": old}
                self.assertEqual(A.picked_icon(), "default")

    def test_icon_picker_in_settings_and_prefs(self):
        """Settings -> Appearance lets the user pick any available icon and saves it in prefs."""
        js, css, i18n = read("app", "app.js"), read("app", "style.css"), read("app", "i18n.js")
        for need in ("APP_ICONS", "icon-pick", "logoSrc", "app_icon"):
            self.assertIn(need, js)
        self.assertIn(".icon-opt", css)
        for k in A.APP_ICONS:
            self.assertIn(f"icon_{k}", i18n)
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, True)
        b = A.Backend.__new__(A.Backend)
        b.demo, b.preflock = False, threading.Lock()
        with mock.patch.dict(A.R.CFG.d, {"data_dir": home}), mock.patch.object(A, "set_app_icon"):
            self.assertEqual(b.api_prefs({"icon": "classic"}).get("icon"), "classic")
            self.assertEqual(b.api_prefs({"icon": "bogus"}).get("icon"), "classic")

    @unittest.skipUnless(PIL, "needs Pillow")
    def test_page_and_mac_logos_are_the_artwork(self):
        """app/logo.png and app/logo-mac.png are the artwork made smaller (packaging/make_icons.py)."""
        for out, (src, n) in {"app/logo.png": ("assets/icon.png", 256),
                              "app/logo-mac.png": ("assets/icon-mac.png", 512)}.items():
            with PIL.open(os.path.join(ROOT, out)) as im:
                self.assertEqual(im.size, (n, n), out)
                got = im.convert("RGBA").getpixel((n // 2, n // 2))
            with PIL.open(os.path.join(ROOT, src)) as im:
                want = im.convert("RGBA").getpixel((512, 512))
            self.assertLessEqual(max(abs(a - b) for a, b in zip(got, want)), 12, out)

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
        self.assertIn('else "app/logo.ico"', read("glintmail.spec"))

    @unittest.skipUnless(PIL, "needs Pillow")
    def test_icons_are_up_to_date(self):
        """Every icon file is what packaging/make_icons.py makes from the artwork in assets/."""
        sys.path.insert(0, os.path.join(ROOT, "packaging"))
        import make_icons
        self.assertEqual(len(make_icons.ICONS), len(A.APP_ICONS))
        self.assertEqual(make_icons.main(check=True), 0, "run python packaging/make_icons.py")

    def test_icon_images_are_plain_bitmaps(self):
        """System.Drawing.Icon — what pywebview uses on Windows — refuses an .ico whose images are
        PNG-compressed ("Argument 'picture' must be a picture that can be used as a Icon"), and the
        app then died before its window opened. Every image in a Windows .ico is a plain bitmap."""
        for _name, (_page, _mac, ico) in A.APP_ICONS.items():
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
            self.assertIn(16, sizes)      # the size of a title bar and of the taskbar
            self.assertIn(256, sizes)     # the size Windows asks for a large view

    def test_windows_window_sets_its_own_icon(self):
        """On Windows the app sets the window's icon itself (LoadImage/SendMessage), so a file
        pywebview would refuse can never stop the window from opening."""
        src = read("glintmail_app.py")
        self.assertIn('icon=None if sys.platform == "win32" else app_icon_file())', src)
        self.assertIn("set_app_icon()", src)


class WindowsTaskbarIcon(unittest.TestCase):
    """Setup's copy runs under the id of its Start menu shortcut, and the taskbar draws the button with that
    shortcut's icon. A shortcut an older copy gave a picked cat icon goes back to the app file's own."""

    def test_the_installed_copy_updates_its_shortcuts(self):
        src = read("glintmail_app.py")
        body = src[src.index("def set_app_icon("):src.index("def win_guid(")]
        self.assertIn('setup_installed() and win_shortcut_icons("" if name == "default" else f)', body)
        self.assertIn("win_taskbar_refresh(WINDOW.hwnd)", body)
        self.assertIn("SetCurrentProcessExplicitAppUserModelID(WIN_APP_ID)", src)
        self.assertIn('AppUserModelID: "{#AppUserModelID}"', read("packaging", "windows", "glintmail.iss"))

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_shortcut_icons(self):
        """Only shortcuts that open the app change, only their icon, and only when it is not that icon already."""
        import subprocess
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        exe = os.path.join(tmp, "Glintmail.exe")
        shutil.copyfile(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "notepad.exe"), exe)
        other = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "notepad.exe")
        script = ";".join("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='%s';$s.Save()"
                          % (os.path.join(tmp, n), t) for n, t in (("Glintmail.lnk", exe), ("Other.lnk", other)))
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], check=True, timeout=60,
                       creationflags=0x08000000)
        ours = os.path.join(tmp, "Glintmail.lnk")
        ico = os.path.join(A.STATIC, "logo.ico")
        self.assertEqual(A.win_shortcut_icons(ico, exe=exe, folders=[tmp]), [ours])
        self.assertEqual(A.win_shortcut_icons(ico, exe=exe, folders=[tmp]), [])        # already so: left alone
        self.assertEqual(A.win_shortcut_icons("", exe=exe, folders=[tmp]), [ours])     # the app's own icon again
        self.assertEqual(A.win_shortcut_icons("", exe=exe, folders=[tmp]), [])

    def test_the_shell_draws_the_shortcuts_again(self):
        """After the shortcuts change, the pinned button and the Start menu draw the new icon once the window has
        closed too: the shell is told its pictures are out of date."""
        src = read("glintmail_app.py")
        body = src[src.index("def set_app_icon("):src.index("def mac_bundle_icon(")]
        self.assertLess(body.index("win_shell_icons_changed()"), body.index("win_taskbar_refresh(WINDOW.hwnd)"))
        fn = src[src.index("def win_shell_icons_changed("):src.index("def win_guid(")]
        self.assertIn("SHChangeNotify(0x08000000", fn)

    def test_notice_icon_is_a_new_path_for_a_new_picture(self):
        """Windows keeps a notice's picture by its path: each picture gets a path of its own; old copies go."""
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        folder = os.path.join(tmp, "glintmail")
        os.makedirs(folder)
        open(os.path.join(folder, "notice-icon.png"), "wb").close()      # the one 0.14.0 kept
        values = {}

        class Key:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        winreg = SimpleNamespace(HKEY_CURRENT_USER=0, REG_SZ=1, CreateKey=lambda *a: Key(),
                                 SetValueEx=lambda k, name, _r, _t, v: values.__setitem__(name, v))
        with mock.patch.object(os, "environ", dict(os.environ, LOCALAPPDATA=tmp)), mock.patch.dict(sys.modules, {"winreg": winreg}):
            A.win_app_id()
        self.assertEqual(os.listdir(folder), [os.path.basename(values["IconUri"])])
        with open(values["IconUri"], "rb") as f, open(os.path.join(A.STATIC, A.APP_ICON[0]), "rb") as g:
            self.assertEqual(f.read(), g.read())


class MacBundleIcon(unittest.TestCase):
    """The picked icon goes on the .app itself, so the Dock and Finder keep it after the app has quit."""

    def setUp(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        self.app = os.path.join(tmp, "Glintmail.app")
        os.makedirs(os.path.join(self.app, "Contents", "MacOS"))
        self.calls = []
        test = self

        class Workspace:
            def setIcon_forFile_options_(self, img, path, opts):
                test.calls.append((img, path))
                icon = os.path.join(path, "Icon\r")
                if img is None:
                    os.path.exists(icon) and os.remove(icon)
                else:
                    open(icon, "wb").close()
                return True

            def noteFileSystemChanged_(self, path):
                pass

        class Image:
            @staticmethod
            def alloc():
                return Image()

            def initWithContentsOfFile_(self, f):
                return ("image", os.path.basename(f))

        ws = Workspace()
        appkit = SimpleNamespace(NSWorkspace=SimpleNamespace(sharedWorkspace=lambda: ws), NSImage=Image)
        for p in (mock.patch.object(A.sys, "platform", "darwin"), mock.patch.dict(sys.modules, {"AppKit": appkit})):
            p.start()
            self.addCleanup(p.stop)

    @unittest.skipIf(sys.platform == "win32", "a file name with a carriage return (Icon\\r) is not allowed on Windows")
    def test_picked_icon_stays_on_the_bundle(self):
        self.assertTrue(A.mac_bundle_icon("classic", bundle=self.app))
        self.assertEqual(self.calls[-1], (("image", "logo-classic-mac.png"), os.path.realpath(self.app)))
        self.assertTrue(os.path.exists(os.path.join(self.app, "Icon\r")))
        self.assertTrue(A.mac_bundle_icon("default", bundle=self.app))      # the bundle's own icon again
        self.assertEqual(self.calls[-1][0], None)
        self.assertFalse(os.path.exists(os.path.join(self.app, "Icon\r")))

    @unittest.skipIf(sys.platform == "win32", "a file name with a carriage return (Icon\\r) is not allowed on Windows")
    def test_at_start_only_when_the_bundle_lacks_it(self):
        self.assertFalse(A.mac_bundle_icon("default", only_if_needed=True, bundle=self.app))
        self.assertTrue(A.mac_bundle_icon("classic", only_if_needed=True, bundle=self.app))   # a new bundle (update)
        self.assertFalse(A.mac_bundle_icon("classic", only_if_needed=True, bundle=self.app))
        self.assertTrue(A.mac_bundle_icon("default", only_if_needed=True, bundle=self.app))
        self.assertEqual(len(self.calls), 2)

    def test_not_on_the_disk_image_or_a_moved_copy(self):
        for b in ("/Volumes/Glintmail/Glintmail.app", "/private/var/folders/x/AppTranslocation/y/d/Glintmail.app"):
            self.assertFalse(A.mac_bundle_icon("classic", bundle=b))
        self.assertEqual(self.calls, [])

    def test_wired_to_the_pick_and_the_start(self):
        src = read("glintmail_app.py")
        prefs = src[src.index("def api_prefs("):src.index("def change_prefs(")]
        self.assertIn('mac_bundle_icon_later(a["icon"])', prefs)
        self.assertIn("mac_bundle_icon_later(picked_icon(), only_if_needed=True)", src)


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
        html, js, css = read("frontend", "src", "Desktop.svelte"), read("app", "app.js"), read("app", "style.css")
        self.assertIn('id="win-ctl"', html)
        self.assertIn("async function winFrame()", js)
        for what in ('"min"', '"max"', '"close"', '"drag"'):
            self.assertIn(what, js)
        self.assertRegex(css, r"\.win-btn\.close:hover \{[^}]*#c42b1c")
        self.assertIn(".frameless .toolbar", css)
        self.assertRegex(css, r"\.frameless \.setup-lang \{[^}]*right: 140px")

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
