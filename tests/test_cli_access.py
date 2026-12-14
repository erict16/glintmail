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
        env = mock.patch.dict(os.environ, {"GLINTMAIL_NO_UPDATE_CHECK": "1"})     # main() looks for updates
        env.start()
        self.addCleanup(env.stop)

    def done(self):
        shutil.rmtree(self.home, ignore_errors=True)
        glintmail.CFG.d["data_dir"] = self.old

    def test_defaults_read_change_and_ask_before_send(self):
        self.assertEqual(glintmail.access(), {"read": True, "write": True, "send": "ask"})
        with open(os.path.join(self.home, "app.json"), "w") as f:
            f.write("not json")
        self.assertEqual(glintmail.access()["send"], "ask")
        set_access(self.home, send="whenever")          # an odd value falls back to ask, not on
        self.assertEqual(glintmail.access()["send"], "ask")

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

    def test_ask_mode_needs_no_yes_and_waits_for_the_owner(self):
        set_access(self.home, send="ask")
        seen = []

        def fake_app():
            while not seen:
                for x in glintmail.take_asks():
                    seen.append(x)
                time.sleep(0.02)
            x = seen[0]
            self.assertTrue(glintmail.claim(x["token"]))
            glintmail.write_answer(x["token"], {"ok": True, "result": {"sent": True}})

        threading.Thread(target=fake_app, daemon=True).start()
        old = glintmail.app_running, glintmail.drafts_only
        glintmail.app_running = lambda: True
        glintmail.drafts_only = lambda i, what: ("Drafts", 1)
        try:
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                glintmail.main(["send", "drafts:1"])
        finally:
            glintmail.app_running, glintmail.drafts_only = old
        self.assertEqual(json.loads(out.getvalue()), {"sent": True})
        self.assertEqual((seen[0]["kind"], seen[0]["id"]), ("send", "drafts:1"))
        self.assertEqual(os.listdir(glintmail.ask_dir()), [])        # the answer is cleaned up

    def test_ask_mode_no_and_no_answer(self):
        old = glintmail.app_running
        glintmail.app_running = lambda: True
        self.addCleanup(setattr, glintmail, "app_running", old)

        def answer_no():
            while True:
                got = glintmail.take_asks()
                if got:
                    glintmail.claim(got[0]["token"])
                    return glintmail.write_answer(got[0]["token"], {"ok": False})
                time.sleep(0.02)

        threading.Thread(target=answer_no, daemon=True).start()
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            glintmail.ask_owner("drafts:1", wait=10)
        self.assertIn("said no", str(e.exception.code))
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            glintmail.ask_owner("drafts:2", wait=0.2)
        self.assertIn("no answer", str(e.exception.code))
        late = glintmail.take_asks()[0]
        self.assertFalse(os.path.exists(os.path.join(glintmail.ask_dir(), late["token"] + ".wait")))  # not waiting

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
        p = self.b.api_prefs({"cli": {"send": "ask"}})
        self.assertEqual(p["cli"], {"read": True, "write": True, "send": "ask"})
        p = self.b.api_prefs({"cli": {"write": False, "send": "always", "read": "no"}})
        self.assertEqual(p["cli"], {"read": True, "write": False, "send": "ask"})
        self.assertEqual(A.R.access(), {"read": True, "write": False, "send": "ask"})
        self.assertEqual(self.b.api_prefs({"cli": {"send": "off"}})["cli"]["send"], "off")

    def draft(self, subject):
        out = self.b.api_prepare_send({"mode": "new", "to": [{"name": "", "addr": "pat@example.com"}],
                                       "subject": subject, "html": "<p>Hello Pat</p>", "atts": []})
        return out["id"]

    def ask(self, mail_id, wait=10, when=None):
        """Run the command's side in a thread; returns (thread, result box) once the app has the question."""
        box = {}

        def cmd():
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    box["r"] = A.R.ask_owner(mail_id, when=when, wait=wait)
            except SystemExit as e:
                box["exit"] = str(e.code)

        old = A.R.app_running
        A.R.app_running = lambda: True
        self.addCleanup(setattr, A.R, "app_running", old)
        th = threading.Thread(target=cmd, daemon=True)
        th.start()
        for _ in range(200):
            self.b.take_asks()
            asks = [x for x in self.b.asks if x["kind"] == "send"]
            if asks:
                return th, box, asks[-1]
            time.sleep(0.02)
        self.fail("the question never reached the app")

    def test_yes_sends_it_from_the_app(self):
        i = self.draft("Agent hello")
        th, box, x = self.ask(i)
        self.assertEqual(x["id"], i)
        self.assertNotIn("token", x)                    # the page never sees the token
        self.assertEqual(self.fronted, [1])             # the window comes to the front for it
        self.assertTrue(self.b.api_cli_answer({"n": x["n"], "ok": True})["sent"])
        th.join(5)
        self.assertTrue(box["r"]["sent"], box)
        sent = self.b.api_list({"folder": "sent"})["rows"]
        self.assertIn("Agent hello", [r["subject"] for r in sent])
        with self.assertRaises(A.ApiError):            # answered: the question is gone
            self.b.api_cli_answer({"n": x["n"], "ok": True})

    def test_no_and_too_late_send_nothing(self):
        i = self.draft("Not this one")
        th, box, x = self.ask(i)
        self.assertEqual(self.b.api_cli_answer({"n": x["n"], "ok": False}), {"sent": False})
        th.join(5)
        self.assertIn("said no", box["exit"])
        th, box, x = self.ask(i, wait=0.1)
        th.join(5)
        self.assertIn("no answer", box["exit"])
        with self.assertRaises(A.ApiError):
            self.b.api_cli_answer({"n": x["n"], "ok": True})
        drafts = self.b.api_list({"folder": "drafts"})["rows"]
        self.assertIn(i, [r["id"] for r in drafts])

    def test_a_command_that_was_stopped_gets_nothing_sent(self):
        i = self.draft("Stopped")
        A.R.tell_app("send", i, "Stopped", to="pat@example.com", token="0123456789abcdef")   # no one waits
        self.b.take_asks()
        x = [x for x in self.b.asks if x["kind"] == "send"][-1]
        with self.assertRaises(A.ApiError):
            self.b.api_cli_answer({"n": x["n"], "ok": True})
        self.assertIn(i, [r["id"] for r in self.b.api_list({"folder": "drafts"})["rows"]])

    def test_yes_with_a_time_schedules_it(self):
        i = self.draft("Later")
        at = int(time.time()) + 3600
        th, box, x = self.ask(i, when=at)
        self.assertEqual(x["when"], at)
        self.b.api_cli_answer({"n": x["n"], "ok": True})
        th.join(5)
        self.assertNotIn("exit", box)
        self.assertEqual([(s["id"], s["at"]) for s in self.b.sched_list()], [(i, at)])


class Page(unittest.TestCase):
    def test_every_language_has_the_new_words(self):
        with open(os.path.join(HERE, "app", "i18n.js"), encoding="utf-8") as f:
            src = f.read()
        block = src[src.index("const MORE7B"):src.index("Object.entries(MORE7B)")]
        keys = ("cli_installed", "cli_not_installed", "cli_access", "cli_read", "cli_read_sub", "cli_write",
                "cli_write_sub", "cli_send", "cli_send_sub", "cli_send_ask", "cli_send_on", "cli_ask_send",
                "cli_ask_schedule", "cli_ask_sub")
        for k in keys:
            self.assertEqual(len(re.findall(r"\b%s:" % k, block)), 8, k)

    def test_the_page_uses_switches_and_asks(self):
        with open(os.path.join(HERE, "app", "app.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('role: "switch"', js)
        self.assertIn('api("cli_answer"', js)
        with open(os.path.join(HERE, "app", "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn('.switch[aria-checked="true"] { background: var(--accent); }', css)


if __name__ == "__main__":
    unittest.main()
