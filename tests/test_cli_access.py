"""Settings > Command line: what the glintmail command may do, enforced by the command itself, and the
question the app asks before a send when Send mail is set to "Ask me each time"."""
import contextlib, io, json, os, re, shutil, sys, tempfile, threading, time, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail  # noqa: E402
import glintmail_app as A  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def set_access(home, **cli):
    os.makedirs(home, exist_ok=True)
    with open(os.path.join(home, "app.json"), "w", encoding="utf-8") as f:
        json.dump({"theme": "dark", "cli": cli}, f)


def run(*argv):
    """glintmail.main as the shell runs it: (exit code, stderr)."""
    err = io.StringIO()
    code = 0
    with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
        try:
            glintmail.main(list(argv))
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
            if isinstance(e.code, str):
                print(e.code, file=err)
    return code, err.getvalue()


class CommandAccess(unittest.TestCase):
    def setUp(self):
        self.old = glintmail.CFG.d["data_dir"]
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        self.home = glintmail.CFG.home
        self.addCleanup(self.done)
        env = mock.patch.object(os, "environ", dict(os.environ, GLINTMAIL_NO_UPDATE_CHECK="1"))     # main() looks for updates
        env.start()
        self.addCleanup(env.stop)

    def done(self):
        shutil.rmtree(self.home, ignore_errors=True)
        glintmail.CFG.d["data_dir"] = self.old

    def test_defaults_read_change_and_send_on(self):
        self.assertEqual(glintmail.access(), {"read": True, "write": True, "send": "on"})
        with open(os.path.join(self.home, "app.json"), "w") as f:
            f.write("not json")
        self.assertEqual(glintmail.access()["send"], "on")
        set_access(self.home, send="ask")               # legacy ask mode maps to on
        self.assertEqual(glintmail.access()["send"], "on")
        set_access(self.home, send="off")
        self.assertEqual(glintmail.access()["send"], "off")

    def test_a_busy_settings_file_is_read_again_not_taken_as_off(self):
        set_access(self.home, send="on")
        real, n = open, [0]

        def busy_once(path, *a, **k):
            if str(path).endswith("app.json") and not n[0]:
                n[0] += 1
                raise PermissionError("the app is swapping it")      # Windows, mid os.replace
            return real(path, *a, **k)

        with mock.patch("builtins.open", busy_once):
            self.assertEqual(glintmail.access()["send"], "on")

    def test_read_off_turns_off_the_rest(self):
        set_access(self.home, read=False, write=True, send="on")
        self.assertEqual(glintmail.access(), {"read": False, "write": False, "send": "off"})

    def test_each_command_needs_its_switch(self):
        need = lambda *argv: glintmail.access_needed(glintmail.parser().parse_args(list(argv)))  # noqa: E731
        for argv in (["search", "x"], ["list"], ["read", "inbox:1"], ["thread", "inbox:1"], ["attach", "inbox:1"],
                     ["people"], ["files"], ["folders"], ["drafts"], ["check", "drafts:1"], ["sync"],
                     ["open", "inbox:1"], ["schedule", "--list"], ["schedule"]):
            self.assertEqual(need(*argv), "read", argv)
        for argv in (["draft", "--to", "a@b.c"], ["mark", "inbox:1", "--read"], ["archive", "inbox:1"],
                     ["move", "inbox:1", "--to", "junk"], ["trash", "inbox:1"], ["delete-draft", "drafts:1"],
                     ["schedule", "drafts:1", "--cancel"]):
            self.assertEqual(need(*argv), "write", argv)
        for argv in (["send", "drafts:1", "--yes"], ["schedule", "drafts:1", "--at", "+1h", "--yes"]):
            self.assertEqual(need(*argv), "send", argv)
        for argv in (["status"], ["setup"], ["update", "--check"]):
            self.assertIsNone(need(*argv), argv)

    def test_send_is_refused_and_says_which_switch(self):
        set_access(self.home, send="off")
        code, err = run("send", "drafts:1", "--yes")
        self.assertNotEqual(code, 0)
        self.assertIn("glintmail send is not allowed", err)
        self.assertIn("Turn on Send mail in Glintmail: Settings > Command line", err)
        code, err = run("schedule", "drafts:1", "--at", "+1h", "--yes")
        self.assertIn("Send mail", err)
        self.assertEqual(glintmail.sched_read(), [])

    def test_change_and_read_refused_name_both_switches(self):
        set_access(self.home, write=False)
        code, err = run("trash", "inbox:1", "--yes")
        self.assertIn("Turn on Change mail in", err)
        set_access(self.home, read=False)
        code, err = run("draft", "--to", "a@b.c", "--subject", "x")
        self.assertIn("Turn on Read mail and Change mail in", err)
        code, err = run("search", "hello", "--no-sync")
        self.assertIn("glintmail search is not allowed. Turn on Read mail in", err)
        code, err = run("send", "drafts:1", "--yes")
        self.assertIn("Turn on Read mail and Send mail in", err)

    def test_allowed_commands_run_and_status_shows_access(self):
        set_access(self.home, send="on")
        a = glintmail.parser().parse_args(["send", "drafts:1", "--yes"])
        self.assertEqual(glintmail.check_access(a)["send"], "on")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            glintmail.main(["status"])
        self.assertEqual(json.loads(out.getvalue())["access"], {"read": True, "write": True, "send": "on"})

    def test_help_tells_agents_about_access(self):
        self.assertIn("Settings > Command line", glintmail.__doc__)


class AppSide(unittest.TestCase):
    """The app keeps the switches in app.json and answers the command's question."""

    def setUp(self):
        self.real_imap = A.R.imap
        cfg = A.R.CFG
        self.b = A.Backend(demo=True)
        self.home = A.R.CFG.home
        self.fronted = []
        self.old_front = A.bring_front
        A.bring_front = lambda: self.fronted.append(1)
        self.addCleanup(self.done, cfg)

    def done(self, cfg):
        A.bring_front = self.old_front
        self.b.close()
        with self.b.dblock:
            self.b.c.close()
        shutil.rmtree(self.home, ignore_errors=True)
        A.R.CFG = cfg

    def test_prefs_keep_only_good_values(self):
        p = self.b.api_prefs({"cli": {"send": "on"}})
        self.assertEqual(p["cli"], {"read": True, "write": True, "send": "on"})
        p = self.b.api_prefs({"cli": {"write": False, "send": "always", "read": "no"}})
        self.assertEqual(p["cli"], {"read": True, "write": False, "send": "on"})
        self.assertEqual(A.R.access(), {"read": True, "write": False, "send": "on"})
        self.assertEqual(self.b.api_prefs({"cli": {"send": "off"}})["cli"]["send"], "off")


class Page(unittest.TestCase):
    def test_every_language_has_the_new_words(self):
        with open(os.path.join(HERE, "app", "i18n.js"), encoding="utf-8") as f:
            src = f.read()
        block = src[src.index("const MORE7B"):src.index("Object.entries(MORE7B)")]
        keys = ("cli_installed", "cli_not_installed", "cli_access", "cli_read", "cli_read_sub", "cli_write",
                "cli_write_sub", "cli_send", "cli_send_sub")
        for k in keys:
            self.assertEqual(len(re.findall(r"\b%s:" % k, block)), 8, k)

    def test_the_page_uses_switches_without_ask_popup(self):
        with open(os.path.join(HERE, "app", "app.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('role: "switch"', js)
        self.assertNotIn('api("cli_answer"', js)
        self.assertNotIn("cli_send_ask", js)
        with open(os.path.join(HERE, "app", "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn('.switch[aria-checked="true"] { background: var(--accent); }', css)
        self.assertNotIn(".ask-mail", css)


if __name__ == "__main__":
    unittest.main()
