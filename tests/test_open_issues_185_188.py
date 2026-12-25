"""Offline tests for #185-#188: the Windows id and its notice choices, the Settings > Apps entry, the spinner in
an empty folder, and the empty reading pane on the list's empty icon's line."""
import os, re, shutil, sys, tempfile, unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail_app as A  # noqa: E402
import glintmail as R  # noqa: E402

HERE = os.path.dirname(__file__)


def read(*parts):
    with open(os.path.join(HERE, "..", *parts), encoding="utf-8-sig") as f:
        return f.read()


def fake_winreg(keys):
    """An in-memory winreg: keys is {path: {name: (value, kind)}}."""
    class Key:
        def __init__(self, path):
            self.path = path

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def open_key(_hk, path, *a):
        if path not in keys:
            raise OSError("no key")
        return Key(path)

    def create_key(_hk, path):
        keys.setdefault(path, {})
        return Key(path)

    def query(k, name):
        if name not in keys[k.path]:
            raise OSError("no value")
        return keys[k.path][name]

    def set_value(k, name, _r, kind, v):
        keys[k.path][name] = (v, kind)
    return SimpleNamespace(HKEY_CURRENT_USER=0, REG_SZ=1, REG_DWORD=4, KEY_QUERY_VALUE=1, KEY_SET_VALUE=2,
                           OpenKey=open_key, CreateKey=create_key, CloseKey=lambda k: None,
                           QueryValueEx=query, SetValueEx=set_value)


class WindowsAppId(unittest.TestCase):
    """#185: Windows notices go under Glintmail's own id; the old id's choices and shortcuts move to it."""

    def test_own_id_everywhere(self):
        self.assertEqual(A.WIN_APP_ID, "io.github.erict16.glintmail")
        self.assertEqual(A.OLD_WIN_APP_ID, "io.github.erict16.ragdoll-mail")
        self.assertIn('#define AppUserModelID "%s"' % A.WIN_APP_ID, read("packaging", "windows", "glintmail.iss"))
        self.assertEqual(A.BUNDLE_ID, "io.github.erict16.ragdoll-mail")     # the Mac app keeps its bundle id

    def test_notices_turned_off_stay_off(self):
        old, new = A.NOTICE_KEY + "\\" + A.OLD_WIN_APP_ID, A.NOTICE_KEY + "\\" + A.WIN_APP_ID
        keys = {old: {"Enabled": (0, 4), "ShowInActionCenter": (0, 4), "LastNotificationAddedTime": (1, 11)}}
        with mock.patch.dict(sys.modules, {"winreg": fake_winreg(keys)}):
            self.assertEqual(A.win_keep_notice_choice(), ["Enabled", "ShowInActionCenter"])
        self.assertEqual(keys[new], {"Enabled": (0, 4), "ShowInActionCenter": (0, 4)})

    def test_the_new_ids_own_choice_stands(self):
        old, new = A.NOTICE_KEY + "\\" + A.OLD_WIN_APP_ID, A.NOTICE_KEY + "\\" + A.WIN_APP_ID
        keys = {old: {"Enabled": (0, 4)}, new: {"Enabled": (1, 4)}}
        with mock.patch.dict(sys.modules, {"winreg": fake_winreg(keys)}):
            self.assertEqual(A.win_keep_notice_choice(), [])
        self.assertEqual(keys[new], {"Enabled": (1, 4)})

    def test_nothing_to_carry(self):
        keys = {}
        with mock.patch.dict(sys.modules, {"winreg": fake_winreg(keys)}):
            self.assertEqual(A.win_keep_notice_choice(), [])
        self.assertEqual(keys, {})

    def test_the_installed_copy_moves_before_it_shows_anything(self):
        src = read("glintmail_app.py")
        body = src[src.index("def run_window("):src.index("webview.create_window(")]
        self.assertIn("for fix in (win_setup_entry, win_keep_notice_choice, win_shortcut_app_ids):", body)
        self.assertLess(body.index("win_shortcut_app_ids"), body.index("SetCurrentProcessExplicitAppUserModelID(WIN_APP_ID)"))

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_shortcut_ids(self):
        """Only shortcuts that open the app and carry the old id take the new one."""
        import subprocess
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        exe = os.path.join(tmp, "Glintmail.exe")
        notepad = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "notepad.exe")
        shutil.copyfile(notepad, exe)
        script = ";".join("$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');$s.TargetPath='%s';$s.Save()"
                          % (os.path.join(tmp, n), t) for n, t in (("Glintmail.lnk", exe), ("Other.lnk", notepad)))
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], check=True, timeout=60,
                       creationflags=0x08000000)
        # a shortcut without an id is not ours to name
        self.assertEqual(A.win_shortcut_app_ids(exe=exe, folders=[tmp]), [])
        self.assertEqual(A.win_shortcut_app_ids(new=A.OLD_WIN_APP_ID, old="", exe=exe, folders=[tmp]),
                         [os.path.join(tmp, "Glintmail.lnk")])
        self.assertEqual(A.win_shortcut_app_ids(exe=exe, folders=[tmp]), [os.path.join(tmp, "Glintmail.lnk")])
        self.assertEqual(A.win_shortcut_app_ids(exe=exe, folders=[tmp]), [])


class SetupEntry(unittest.TestCase):
    """#186: Settings > Apps names the installed copy as it is."""

    def test_an_old_entry_is_put_right(self):
        keys = {A.SETUP_KEY: {"DisplayName": ("Ragdoll Mail", 1), "DisplayVersion": ("0.13.1", 1),
                              "DisplayIcon": (r"C:\P\Ragdoll Mail\Ragdoll Mail.exe", 1), "Publisher": ("Glintmail", 1),
                              "MajorVersion": (0, 4), "MinorVersion": (13, 4), "InstallLocation": (r"C:\P\Ragdoll Mail\\", 1)}}
        exe = r"C:\P\Ragdoll Mail\Glintmail.exe"
        with mock.patch.dict(sys.modules, {"winreg": fake_winreg(keys)}):
            self.assertEqual(A.win_setup_entry(exe=exe, version="0.16.2"),
                             ["DisplayName", "DisplayVersion", "DisplayIcon", "MinorVersion"])
            self.assertEqual(A.win_setup_entry(exe=exe, version="0.16.2"), [])     # right already: left alone
        k = keys[A.SETUP_KEY]
        self.assertEqual(k["DisplayName"], ("Glintmail", 1))
        self.assertEqual(k["DisplayVersion"], ("0.16.2", 1))
        self.assertEqual(k["DisplayIcon"], (exe, 1))
        self.assertEqual(k["MinorVersion"], (16, 4))
        self.assertEqual(k["InstallLocation"], (r"C:\P\Ragdoll Mail\\", 1))     # where Setup put it stays

    def test_no_entry_no_change(self):
        with mock.patch.dict(sys.modules, {"winreg": fake_winreg({})}):
            with self.assertRaises(OSError):
                A.win_setup_entry(exe="x", version="1.0")


class AppExe(unittest.TestCase):
    """The setup entry and the shortcuts name Glintmail.exe, also when glintmail-cli.exe opened the window."""

    def test_the_window_exe_beside_the_cli(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        cli, gui = os.path.join(d, "glintmail-cli.exe"), os.path.join(d, A.APP_NAME + ".exe")
        open(cli, "w").close()
        with mock.patch.object(A.sys, "executable", cli):
            self.assertEqual(A.win_app_exe(), cli)          # no window exe beside it: itself
            open(gui, "w").close()
            self.assertEqual(A.win_app_exe(), gui)


class EmptyFolderSpinner(unittest.TestCase):
    """#187: the spinner shows only with "Getting your mail…", and only while a sync can bring mail here."""

    @classmethod
    def setUpClass(cls):
        cls.cfg = R.CFG
        cls.b = A.Backend(demo=True)

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        shutil.rmtree(A.R.CFG.home, ignore_errors=True)
        A.R.CFG = cls.cfg

    def test_list_says_whether_the_folder_was_ever_fetched(self):
        self.assertIs(self.b.api_list({"folder": "archive"})["fetched"], True)       # demo: all there
        folder = R.CFG.folders.get("archive", "archive")
        with mock.patch.object(self.b, "demo", False), mock.patch.object(self.b, "extra_folders", lambda: []):
            self.b.exec("delete from state where folder=?", (folder,))
            self.assertIs(self.b.api_list({"folder": "archive"})["fetched"], False)
            self.b.exec("insert or replace into state values(?, ?)", (folder, 1))
            self.assertIs(self.b.api_list({"folder": "archive"})["fetched"], True)

    def test_spinner_and_words_go_together(self):
        js = read("app", "app.js")
        body = js[js.index("function renderRows()"):js.index("const html = S.rows.map(rowTemplate);")]
        self.assertIn('const waiting = !S.query && !filtered && S.syncing && (S.folder === "inbox" || S.unfetched);', body)
        self.assertIn('waiting ? t("syncing") : t("no_mail")', body)
        self.assertIn('${waiting ? icon("loader-circle", "big spin")', body)
        self.assertNotIn("S.syncing && !S.query && !filtered ?", body)

    def test_a_finished_sync_asks_again(self):
        js = read("app", "app.js")
        self.assertIn("if (!offset) unfetched = r.fetched === false;", js)
        self.assertIn("(wasSyncing && !S.syncing && S.unfetched)", js)


def rules():
    """selector -> body of its first rule (the wide window's; narrow-window rules come later, in @media)."""
    text = re.sub(r"/\*.*?\*/", "", read("app", "style.css"), flags=re.S)
    out = {}
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", text):
        out.setdefault(m.group(1).strip(), m.group(2))
    return out


def pad(body):
    """(top, bottom) of a `padding:` with two to four lengths in px."""
    raw = re.search(r"(?:^|;)\s*padding:\s*([^;]+)", body).group(1)
    raw = re.sub(r"calc\((\d+)px \+ var\(--list-lead, 0px\)\)", r"\1px", raw)     # no search row: 0
    v = [int(x) for x in raw.replace("px", "").split()]
    return v[0], v[2] if len(v) > 2 else v[0]


class EmptyPane(unittest.TestCase):
    """#188: the empty reading pane shows the Lucide mail icon on the line of the list's empty icon."""

    def test_the_welcome(self):
        """#218: empty reading pane drops 'No mail selected' and renders a calm monochrome paper-plane & dashed
        flight-trail inline SVG backdrop, keeping the unread pill when there is unread mail."""
        js = read("app", "app.js")
        self.assertNotIn("EMPTY_MARK", js)
        self.assertNotIn("EMPTY_PLANE", js)
        self.assertIn('$("#pane").replaceChildren(welcome());', js)
        w = js[js.index("function welcome()"):]
        w = w[:w.index("\n}\n")]
        self.assertNotIn("we-words", w)
        self.assertIn('class: "we-backdrop"', w)
        self.assertIn('aria-hidden="true"', w)
        self.assertIn('class="we-trail"', w)
        self.assertIn('class="we-plane"', w)
        self.assertIn("const r = S.rows.find((x) => x.unread); if (r) selectRow(r.id);", w)
        self.assertIn("unread.hidden = !n;", w)
        self.assertIn("if (!init && !box.isConnected) { if (welcomePaint === paint) welcomePaint = null; return; }", w)
        self.assertNotIn("setInterval", w)
        for k in ("logoSrc", "pointermove", "aura", "we-when", "HM"):
            self.assertNotIn(k, w)
        css = read("app", "style.css")
        self.assertIn(".we-backdrop", css)
        self.assertIn("stroke-dasharray: 2 9", css)
        self.assertIn("vector-effect: non-scaling-stroke", css)
        self.assertIn("pointer-events: none", css)
        for k in ("we-aura", "we-float", "we-drift", "we-when", "radial-gradient(circle, color-mix(in srgb, var(--accent)"):
            self.assertNotIn(k, css)
        self.assertNotIn("empty-mark", css)

    def test_same_size_and_colour(self):
        r = rules()
        self.assertEqual(r[".pane-empty .i.big"].strip(), r[".rows-empty .i.big"].strip())
        for k in ("color: var(--text-3)", "gap: 10px", "flex-direction: column", "min-height: 100%", "box-sizing: border-box"):
            self.assertIn(k, r[".pane-empty"])
            self.assertIn(k, r[".rows-empty"])
        self.assertIn("text-align: center", r[".pane-empty"])

    def test_same_line(self):
        """Both columns start under a header of one height; the pane's padding is the list's and its empty block's
        added up, so the two icons have the same space above and below them."""
        r = rules()
        self.assertIn("height: var(--head-h)", r[".list-head"])
        self.assertIn("height: var(--head-h)", r[".toolbar"])
        rows, empty, pane = pad(r[".rows"]), pad(r[".rows-empty"]), pad(r[".pane-empty"])
        self.assertEqual(pane, (rows[0] + empty[0], rows[1] + empty[1]))
        self.assertNotIn("padding", r[".pane"])

    def test_same_line_while_searching(self):
        """The search's scope row sits over the list: the pane's icon moves down by its height too."""
        self.assertIn("calc(22px + var(--list-lead, 0px))", rules()[".pane-empty"])
        js = read("app", "app.js")
        self.assertIn('$("#app").style.setProperty("--list-lead", (scopeBar && !scopeBar.hidden ? scopeBar.offsetHeight : 0) + "px");', js)
        body = js[js.index("function drawScopes()"):js.index("function leadHeight()")]
        self.assertIn("if (scopeBar.hidden) return leadHeight();", body)
        self.assertIn("  leadHeight();\n}", body)


if __name__ == "__main__":
    unittest.main()
