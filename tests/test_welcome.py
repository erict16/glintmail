"""The first run (app.js showSetup): the connection test can check one server at a time, so the screen ticks off
the incoming server, then the outgoing one; every language has the screen's words."""
import json, os, re, subprocess, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail_app as A  # noqa: E402

APP = os.path.join(os.path.dirname(A.__file__), "app")


class FakeImap:
    def __init__(self, *a, **k):
        self.calls = []

    def login(self, user, pw):
        pass

    def list(self):
        return "OK", [b'(\\HasNoChildren \\Sent) "/" "Sent"', b'(\\HasNoChildren) "/" "INBOX"']

    def logout(self):
        pass


class FakeSmtp:
    def login(self, user, pw):
        pass

    def quit(self):
        pass


class OneServer(unittest.TestCase):
    def setUp(self):
        self.b = object.__new__(A.Backend)
        self.b.demo = False
        self.args = {"user": "pat@example.com", "password": "pw", "imap_host": "imap.example.com", "imap_port": 993,
                     "smtp_host": "smtp.example.com", "smtp_port": 465}

    def run_test(self, **extra):
        imap = mock.MagicMock(side_effect=FakeImap)
        smtp = mock.MagicMock(return_value=FakeSmtp())
        with mock.patch.object(A.imaplib, "IMAP4_SSL", imap), mock.patch.object(A.R, "smtp_open", smtp):
            out = self.b.api_test({**self.args, **extra})
        return out, imap.call_count, smtp.call_count

    def test_both_servers_by_default(self):
        out, i, s = self.run_test()
        self.assertEqual((i, s), (1, 1))
        self.assertEqual(out["folders"].get("sent"), "Sent")

    def test_incoming_only(self):
        out, i, s = self.run_test(only="imap")
        self.assertEqual((i, s), (1, 0))
        self.assertEqual(out["folders"].get("sent"), "Sent")

    def test_outgoing_only(self):
        out, i, s = self.run_test(only="smtp")
        self.assertEqual((i, s), (0, 1))
        self.assertEqual(out["folders"], {})

    def test_still_needs_a_password(self):
        self.args["password"] = ""
        with mock.patch.object(A.R, "find_password", return_value=None), mock.patch.object(A.R, "keychain_get", return_value=None):
            with self.assertRaises(Exception) as e:
                self.b.api_test({**self.args, "only": "smtp"})
        self.assertIn("password", str(e.exception))


class Words(unittest.TestCase):
    def test_every_language_has_the_first_run_words(self):
        node = "node"
        try:
            subprocess.run([node, "--version"], capture_output=True, check=True)
        except (OSError, subprocess.CalledProcessError):
            self.skipTest("no node")
        js = ("import(require('url').pathToFileURL(%s).href).then((m) => { const L = m.LANGS, out = {}; for (const k in L) out[k] = Object.keys(L.en)"
              ".filter((x) => x.startsWith('wz_') && !(x in L[k])); console.log(JSON.stringify(out)); })"
              % json.dumps(os.path.join(APP, "i18n.js")))
        missing = json.loads(subprocess.run([node, "-e", js], capture_output=True, text=True, check=True).stdout)
        self.assertEqual({k: v for k, v in missing.items() if v}, {})

    def test_the_screen_uses_only_words_that_exist(self):
        src = open(os.path.join(APP, "app.js"), encoding="utf-8").read()
        i18n = open(os.path.join(APP, "i18n.js"), encoding="utf-8").read()
        used = set(re.findall(r't\("(wz_[a-z0-9_]+)"[,)]', src))
        used |= {"wz_p%d_t" % k for k in range(1, 5)} | {"wz_p%d_d" % k for k in range(1, 4)} | {"wz_p4_d_mac", "wz_p4_d_win"}
        for k in sorted(used):
            self.assertIn(k + ":", i18n, k)


if __name__ == "__main__":
    unittest.main()
