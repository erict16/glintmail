"""Offline tests for the Windows setup.exe (#128) and the app updating itself with it (#76)."""
import hashlib, importlib.util, io, json, os, re, shutil, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import ragdoll_app as A  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
SETUP = b"MZ" + b"\x00" * 5000


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8-sig") as f:
        return f.read()


class FakeAnswer(io.BytesIO):
    def __init__(self, data, length=None):
        super().__init__(data)
        self.headers = {"Content-Length": str(len(data) if length is None else length)}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def asset(data=SETUP, digest=None, size=None):
    return {"url": "https://example.invalid/setup.exe", "size": len(data) if size is None else size,
            "digest": "sha256:" + hashlib.sha256(data).hexdigest() if digest is None else digest}


class DownloadSetup(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.dest = os.path.join(self.dir, "update", "ragdoll-mail-9.9.9-setup.exe")

    def get(self, a, data=SETUP, length=None):
        with mock.patch.object(A.urllib.request, "urlopen", lambda *x, **k: FakeAnswer(data, length)):
            A.download_setup(a, self.dest)

    def assert_refused(self, a, data=SETUP, msg=A.INSTALL_BAD_MSG, length=None):
        with self.assertRaises(A.ApiError) as e:
            self.get(a, data, length)
        self.assertEqual(str(e.exception), msg)
        self.assertFalse(os.path.exists(self.dest))
        self.assertEqual([n for n in os.listdir(os.path.dirname(self.dest))], [])   # no .part left either

    def test_a_good_setup_is_kept(self):
        seen = []
        with mock.patch.object(A.urllib.request, "urlopen", lambda *x, **k: FakeAnswer(SETUP)):
            A.download_setup(asset(), self.dest, lambda d, t: seen.append((d, t)))
        with open(self.dest, "rb") as f:
            self.assertEqual(f.read(), SETUP)
        self.assertEqual(seen[-1], (len(SETUP), len(SETUP)))

    def test_a_wrong_sha256_is_refused(self):
        self.assert_refused(asset(digest="sha256:" + "0" * 64))

    def test_no_sha256_is_refused(self):
        with self.assertRaises(A.ApiError):
            self.get(asset(digest=""))
        self.assertFalse(os.path.exists(self.dest))

    def test_a_short_download_is_refused(self):
        self.assert_refused(asset(size=len(SETUP) + 10), msg=A.INSTALL_FAIL_MSG)

    def test_a_download_that_is_no_program_is_refused(self):
        data = b"<html>rate limited</html>"
        self.assert_refused(asset(data), data)


class Offer(unittest.TestCase):
    """What "Update" does depends on where this copy came from."""
    RELEASE = {"tag_name": "v99.0.0", "html_url": "https://example.invalid/r",
               "assets": [{"name": A.SETUP_ASSET, "browser_download_url": "https://example.invalid/s.exe",
                           "size": 10, "digest": "sha256:" + "a" * 64},
                          {"name": "ragdoll-mail-windows.zip", "browser_download_url": "https://example.invalid/z"}]}

    def check(self, platform="win32", exe=r"C:\Users\x\AppData\Local\Programs\Ragdoll Mail\Ragdoll Mail.exe"):
        b = A.Backend.__new__(A.Backend)
        b.update, b.update_at, b.update_setup = None, 0, None
        answer = FakeAnswer(json.dumps(self.RELEASE).encode())
        with mock.patch.object(A, "FROZEN", True), mock.patch.object(A.sys, "platform", platform), \
                mock.patch.object(A.sys, "executable", exe), \
                mock.patch.object(A.urllib.request, "urlopen", lambda *x, **k: answer), \
                mock.patch.object(A, "brew_cask", lambda: False):
            return b.check_update(), b

    def test_windows_installs_from_the_app(self):
        up, b = self.check()
        self.assertTrue(up["install"])
        self.assertEqual(b.update_setup["url"], "https://example.invalid/s.exe")

    def test_winget_copy_is_told_its_command(self):
        up, _ = self.check(exe=r"C:\Users\x\AppData\Local\Microsoft\WinGet\Packages\erict16.RagdollMail\Ragdoll Mail.exe")
        self.assertEqual(up.get("command"), A.WINGET_UPGRADE)
        self.assertNotIn("install", up)

    def test_mac_opens_the_download_page(self):
        up, _ = self.check(platform="darwin", exe="/Applications/Ragdoll Mail.app/Contents/MacOS/ragdoll-mail")
        self.assertNotIn("install", up)
        self.assertEqual(up["url"], "https://example.invalid/r")


class Restart(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, True)
        b = A.Backend.__new__(A.Backend)
        b.demo, b.rev = False, 0
        b.update = {"version": "99.0.0", "install": True, "step": "ready"}
        b.update_file = os.path.join(self.home, "update", "ragdoll-mail-99.0.0-setup.exe")
        os.makedirs(os.path.dirname(b.update_file))
        with open(b.update_file, "wb") as f:
            f.write(SETUP)
        b.update_dir = lambda: os.path.join(self.home, "update")
        self.b, self.busy, self.ran, self.closed = b, (0, 0), [], []
        b.send_state = lambda: self.busy
        for name, value in (("run_setup", lambda p, pid: self.ran.append((p, pid))),
                            ("close_window", lambda: self.closed.append(1))):
            p = mock.patch.object(A, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(setattr, A.WINDOW, "quit_ok", A.WINDOW.quit_ok)

    def test_never_while_a_mail_is_on_its_way(self):
        self.busy = (1, 0)
        with self.assertRaises(A.ApiError) as e:
            self.b.api_restart_update({})
        self.assertEqual(str(e.exception), A.INSTALL_BUSY_MSG)
        self.assertEqual(self.ran, [])

    def test_runs_the_setup_and_quits(self):
        r = self.b.api_restart_update({})
        self.assertEqual(self.ran, [(self.b.update_file, os.getpid())])
        self.assertEqual(r["update"]["step"], "restarting")
        self.assertTrue(A.WINDOW.quit_ok)
        with open(os.path.join(self.home, "update", "note.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["to"], "99.0.0")

    def test_the_note_after_the_restart(self):
        self.b.api_restart_update({})
        n = self.b.update_note()
        self.assertEqual((n["ok"], n["to"]), (False, "99.0.0"))     # this test runs the old version still
        self.b.api_update_note_seen({})
        self.assertIsNone(self.b.update_note())
        self.assertFalse(os.path.exists(self.b.update_file))

    def test_nothing_ready_nothing_runs(self):
        os.remove(self.b.update_file)
        with self.assertRaises(A.ApiError):
            self.b.api_restart_update({})
        self.assertEqual(self.ran, [])


class Installer(unittest.TestCase):
    """The installer script, the build and the app agree on the names they share."""
    def test_names_match(self):
        iss = read("packaging", "windows", "ragdoll-mail.iss")
        guid = re.search(r"AppId=\{\{([0-9A-F-]+)\}", iss).group(1)
        self.assertIn("{%s}_is1" % guid, A.SETUP_KEY)
        self.assertIn("OutputBaseFilename=%s" % A.SETUP_ASSET[:-4], iss)
        self.assertIn('#define AppUserModelID "%s"' % A.WIN_APP_ID, iss)
        self.assertIn("OURS = '%s'" % A.R.OURS, iss)
        self.assertIn("/waitpid", iss)
        self.assertIn("PrivilegesRequired=lowest", iss)

    def test_build_makes_and_ships_the_setup(self):
        yml = read(".github", "workflows", "build.yml")
        self.assertIn("packaging/windows/ragdoll-mail.iss", yml)
        self.assertIn(A.SETUP_ASSET, yml)
        pin = json.loads(read("packaging", "windows", "installer.json"))
        self.assertRegex(pin["sha256"], r"^[0-9a-f]{64}$")
        self.assertIn(pin["version"].replace(".", "_"), pin["url"])

    def test_windows_build_is_a_folder(self):
        spec = read("ragdoll-mail.spec")
        self.assertIn('COLLECT(exe, a.binaries, a.datas, cli, c.binaries, c.datas, name="Ragdoll Mail")', spec)

    @unittest.skipUnless(sys.platform == "win32", "the pictures use Windows' own fonts")
    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow is installed for the build, not for the tests")
    def test_every_picture_the_setup_loads_is_made(self):
        """Light and dark, 1x and 2x (the 2x set is taken above 125%), both languages for the buttons."""
        sys.path.insert(0, os.path.join(ROOT, "packaging", "windows"))
        import make_installer_art as art
        out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, out, True)
        with mock.patch.object(art, "OUT", out), mock.patch("builtins.print"):
            art.main()
        made = set(os.listdir(out))
        iss = read("packaging", "windows", "ragdoll-mail.iss")
        plain = set(re.findall(r"ArtName\('(\w+)'\)", iss))
        lang = set(re.findall(r"LangArt\('(\w+)'\)", iss))
        self.assertTrue(plain and lang)
        for theme in ("light", "dark"):
            for tag in ("", "@2x"):
                for b in plain:
                    self.assertIn("%s_%s%s.bmp" % (b, theme, tag), made)
                for b in lang:
                    for l in ("en", "zh"):
                        self.assertIn("%s_%s_%s%s.bmp" % (b, l, theme, tag), made)

    def test_both_languages_have_every_word(self):
        iss = read("packaging", "windows", "ragdoll-mail.iss")
        en = set(re.findall(r"^en\.(\w+)=", iss, re.M))
        zh = set(re.findall(r"^zh\.(\w+)=", iss, re.M))
        self.assertEqual(en, zh)
        for k in re.findall(r"CustomMessage\('(\w+)'\)", iss) + ["Slide1", "Slide2", "Slide3", "Slide4"]:
            self.assertIn(k, en)


if __name__ == "__main__":
    unittest.main()
