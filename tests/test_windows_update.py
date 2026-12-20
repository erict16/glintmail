"""Offline tests for the Windows setup.exe (#128) and the app updating itself with it (#76)."""
import hashlib, importlib.util, io, json, os, re, shutil, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail_app as A  # noqa: E402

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
        self.dest = os.path.join(self.dir, "update", "glintmail-9.9.9-setup.exe")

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
                          {"name": "glintmail-windows.zip", "browser_download_url": "https://example.invalid/z"}]}

    def check(self, platform="win32", exe=r"C:\Users\x\AppData\Local\Programs\Glintmail\Glintmail.exe"):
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
        up, _ = self.check(exe=r"C:\Users\x\AppData\Local\Microsoft\WinGet\Packages\erict16.Glintmail\Glintmail.exe")
        self.assertEqual(up.get("command"), A.WINGET_UPGRADE)
        self.assertNotIn("install", up)

    def test_mac_opens_the_download_page(self):
        up, _ = self.check(platform="darwin", exe="/Applications/Glintmail.app/Contents/MacOS/glintmail")
        self.assertNotIn("install", up)
        self.assertEqual(up["url"], "https://example.invalid/r")


class Restart(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, True)
        b = A.Backend.__new__(A.Backend)
        b.demo, b.rev = False, 0
        b.update = {"version": "99.0.0", "install": True, "step": "ready"}
        b.update_file = os.path.join(self.home, "update", "glintmail-99.0.0-setup.exe")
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

    def test_the_quitting_copy_keeps_its_hands_off_the_update(self):
        # 0.17.0 and 0.19.0 had to be updated twice: a status asked while the app was quitting read the note as
        # "the update failed" and cleared the folder, taking the new app before the helper could put it in.
        self.b.api_restart_update({})
        self.assertIsNone(self.b.update_note())
        self.b.api_update_note_seen({})
        self.assertTrue(os.path.exists(self.b.update_file))
        self.assertTrue(os.path.exists(os.path.join(self.home, "update", "note.json")))

    def next_start(self):
        """The new copy after the restart: another process, nothing on its way."""
        path = os.path.join(self.home, "update", "note.json")
        with open(path, encoding="utf-8") as f:
            n = json.load(f)
        n["pid"] = os.getpid() + 1
        with open(path, "w", encoding="utf-8") as f:
            json.dump(n, f)
        self.b.update = None

    def test_the_note_after_the_restart(self):
        self.b.api_restart_update({})
        self.next_start()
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


def notes_script():
    spec = importlib.util.spec_from_file_location("release_notes", os.path.join(ROOT, "packaging", "release_notes.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class WhatsNew(unittest.TestCase):
    """The update window shows what the new version brings; the first start after an update shows it once."""
    LANGS = [x for x in A.LANGS if x != "system"]

    def test_this_versions_notes_are_written_in_every_language(self):
        n = A.own_notes()
        self.assertIsNotNone(n, "app/whatsnew.json must be for %s" % A.__version__)
        with open(A.WHATSNEW, encoding="utf-8") as f:
            raw = json.load(f)
        for s in raw["sections"]:
            for x in ([s["title"]] if "title" in s else []) + s["items"]:
                self.assertEqual(sorted(x), sorted(self.LANGS), x.get("en"))
                for text in x.values():
                    self.assertEqual(text.count("`") % 2, 0, text)

    def test_the_release_text_carries_the_notes(self):
        with open(A.WHATSNEW, encoding="utf-8") as f:
            raw = json.load(f)
        body = notes_script().text(raw) + "\n## What's Changed\n* a pull request -- with dashes --> here\n"
        block = body[body.index("<!-- glintmail-whatsnew"):body.index("-->")]
        self.assertNotIn("--", block[4:])           # one HTML comment, whatever the notes say
        got = A.release_notes({"tag_name": "v" + raw["version"], "body": body})
        self.assertEqual(got, A.clean_notes(raw))
        self.assertIn("- " + raw["sections"][0]["items"][0]["en"], body)     # the release page reads it too

    def test_notes_for_another_version_or_none_are_left_out(self):
        body = notes_script().text({"version": "1.0.0", "sections": [{"items": [{"en": "x"}]}]})
        self.assertIsNone(A.release_notes({"tag_name": "v2.0.0", "body": body}))
        self.assertIsNone(A.release_notes({"tag_name": "v2.0.0", "body": "## What's Changed\n* x"}))
        self.assertIsNone(A.release_notes({"tag_name": "v1.0.0", "body": "<!-- glintmail-whatsnew {bad json} -->"}))

    def test_odd_notes_are_cut_to_what_can_be_shown(self):
        d = {"version": "1.0.0", "sections": [
            {"title": {"en": "New", "xx": "dropped"}, "items": [{"en": "kept " + "a" * 500}, {"zh-Hans": "no English"}, "text", None]},
            {"items": [{"fr": "no English"}]}, "junk"]}
        n = A.clean_notes(d)
        self.assertEqual(len(n["sections"]), 1)
        self.assertEqual(n["sections"][0]["title"], {"en": "New"})
        self.assertEqual([len(x["en"]) for x in n["sections"][0]["items"]], [400])
        self.assertIsNone(A.clean_notes({"version": 1, "sections": d["sections"]}))

    def test_the_update_carries_the_releases_notes(self):
        with open(A.WHATSNEW, encoding="utf-8") as f:
            raw = json.load(f)
        rel = dict(Offer.RELEASE, tag_name="v" + raw["version"], body=notes_script().text(raw))
        with mock.patch.object(Offer, "RELEASE", rel), mock.patch.object(A, "__version__", "0.0.1"):
            up, _ = Offer("test_windows_installs_from_the_app").check()
        self.assertEqual(up["notes"], A.clean_notes(raw))

    def backend(self, home, prefs=None):
        b = A.Backend.__new__(A.Backend)
        b.demo, b.preflock = False, __import__("threading").Lock()
        if prefs is not None:
            with open(os.path.join(home, "app.json"), "w", encoding="utf-8") as f:
                json.dump(prefs, f)
        return b

    def run_whatsnew(self, prefs=None, configured=True):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, True)
        with mock.patch.dict(A.R.CFG.d, {"data_dir": home}), mock.patch.object(A, "configured", lambda: configured):
            b = self.backend(home, prefs)
            first = b.whatsnew()
            if first:
                b.api_whatsnew_seen({})
            return first, b.whatsnew(), b.prefs()

    def test_once_after_an_update(self):
        first, again, p = self.run_whatsnew({"ran_version": "0.0.1"})
        self.assertEqual(first, A.own_notes())
        self.assertIsNone(again)
        self.assertEqual(p["ran_version"], A.__version__)

    def note(self, home, to):
        os.makedirs(os.path.join(home, "update"), exist_ok=True)
        with open(os.path.join(home, "update", "note.json"), "w", encoding="utf-8") as f:
            json.dump({"from": "0.0.1", "to": to, "at": int(__import__("time").time())}, f)

    def run_after(self, to):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, True)
        self.note(home, to)
        with mock.patch.dict(A.R.CFG.d, {"data_dir": home}), mock.patch.object(A, "configured", lambda: True):
            b = self.backend(home, {"ran_version": "0.0.1"})
            return b.whatsnew(), b.update_note(), b.prefs()

    def test_updated_in_the_app_the_list_is_not_shown_again(self):
        # #143: the update window showed what's new before the restart; after it, only the short note
        first, note, p = self.run_after(A.__version__)
        self.assertIsNone(first)
        self.assertTrue(note["ok"])
        self.assertEqual(p["ran_version"], A.__version__)

    def test_a_failed_update_in_the_app_changes_nothing(self):
        first, note, _ = self.run_after("99.0.0")
        self.assertFalse(note["ok"])
        self.assertEqual(first, A.own_notes())

    def test_an_older_copy_without_the_note_counts_as_updated(self):
        first, _, _ = self.run_whatsnew({"theme": "dark"})
        self.assertEqual(first, A.own_notes())

    def test_a_new_mailbox_is_not_told(self):
        first, again, p = self.run_whatsnew(None, configured=False)
        self.assertIsNone(first)
        self.assertEqual(p["ran_version"], A.__version__)

    def test_the_prefs_take_only_a_version(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home, True)
        with mock.patch.dict(A.R.CFG.d, {"data_dir": home}):
            p = self.backend(home).change_prefs({"ran_version": "1.2.3", "update_shown": "<b>", "theme": "dark"})
        self.assertEqual(p.get("ran_version"), "1.2.3")
        self.assertNotIn("update_shown", p)


class Installer(unittest.TestCase):
    """The installer script, the build and the app agree on the names they share."""
    def test_names_match(self):
        iss = read("packaging", "windows", "glintmail.iss")
        guid = re.search(r"AppId=\{\{([0-9A-F-]+)\}", iss).group(1)
        self.assertIn("{%s}_is1" % guid, A.SETUP_KEY)
        self.assertIn("OutputBaseFilename=%s" % A.SETUP_ASSET[:-4], iss)
        self.assertIn('#define AppUserModelID "%s"' % A.WIN_APP_ID, iss)
        self.assertIn("OURS = '%s'" % A.R.OURS, iss)
        self.assertIn("/waitpid", iss)
        self.assertIn("PrivilegesRequired=lowest", iss)

    def test_an_update_keeps_the_desktop_as_it_is(self):
        iss = read("packaging", "windows", "glintmail.iss")
        want = iss[iss.index("function WantDesktopIcon"):]
        want = want[:want.index("\nend;")]
        self.assertIn("if WizardSilent then", want)
        self.assertIn("FileExists(ExpandConstant('{userdesktop}\\Glintmail.lnk'))", want)
        self.assertIn("Check: WantDesktopIcon", iss)

    def test_build_makes_and_ships_the_setup(self):
        yml = read(".github", "workflows", "build.yml")
        self.assertIn("packaging/windows/glintmail.iss", yml)
        self.assertIn(A.SETUP_ASSET, yml)
        pin = json.loads(read("packaging", "windows", "installer.json"))
        self.assertRegex(pin["sha256"], r"^[0-9a-f]{64}$")
        self.assertIn(pin["version"].replace(".", "_"), pin["url"])

    def test_windows_build_is_a_folder(self):
        spec = read("glintmail.spec")
        self.assertIn('COLLECT(exe, a.binaries, a.datas, cli, c.binaries, c.datas, name="Glintmail")', spec)

    def test_app_and_command_line_have_different_names(self):
        """Windows file names ignore case: a command line called glintmail.exe overwrote Glintmail.exe,
        so the app opened as the command line and closed at once."""
        spec = read("glintmail.spec")
        windows = spec[spec.index("else:"):]
        names = re.findall(r'EXE\(.*?name="([^"]+)"', windows)
        self.assertEqual(len(names), 2)
        self.assertNotEqual(names[0].lower(), names[1].lower())
        iss = read("packaging", "windows", "glintmail.iss")
        self.assertIn('#define AppExe "%s.exe"' % names[0], iss)
        self.assertIn("\\%s.exe\" %%*" % names[1], iss)
        self.assertNotIn("\\glintmail.exe\" %*", iss)
        with mock.patch.object(A.R, "FROZEN", True), mock.patch.object(A.R.sys, "platform", "win32"), \
                mock.patch.object(A.R.sys, "executable", os.path.join("x", "Glintmail.exe")):
            self.assertEqual(os.path.basename(A.R.cli_argv()[0]), names[1] + ".exe")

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
        iss = read("packaging", "windows", "glintmail.iss")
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

    def test_the_pictures_take_the_app_s_colours(self):
        """The installer's buttons are drawn in the app's blue: a new accent in style.css reaches them too."""
        css, art = read("app", "style.css"), read("packaging", "windows", "make_installer_art.py")
        dark = css.index(':root[data-theme="dark"]')
        want = {"light": css[:dark], "dark": css[dark:]}
        for theme, part in want.items():
            row = re.search(r'"%s": \{(.*?)\}' % theme, art, re.S).group(1)
            for key, var in (("accent", "--accent"), ("bg", "--bg")):
                self.assertIn('"%s": "%s"' % (key, re.search(var + r":\s*(#[0-9a-f]{6})", part).group(1)), row, (theme, key))

    def test_both_languages_have_every_word(self):
        iss = read("packaging", "windows", "glintmail.iss")
        en = set(re.findall(r"^en\.(\w+)=", iss, re.M))
        zh = set(re.findall(r"^zh\.(\w+)=", iss, re.M))
        self.assertEqual(en, zh)
        for k in re.findall(r"CustomMessage\('(\w+)'\)", iss) + ["Slide1", "Slide2", "Slide3", "Slide4"]:
            self.assertIn(k, en)


if __name__ == "__main__":
    unittest.main()
