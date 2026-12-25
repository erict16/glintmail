"""Tests for templates with {{placeholder}} variables, stable CLI error codes, and on_new_mail hooks."""
import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail as R  # noqa: E402


class TemplatesHooksErrors(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.old_cfg = R.CFG
        R.CFG = R.Cfg({**R.DEFAULTS, "user": "me@example.com", "data_dir": self.td.name})

    def tearDown(self):
        R.CFG = self.old_cfg
        self.td.cleanup()

    def test_template_save_list_render_delete(self):
        R.cmd_template(R.parser().parse_args([
            "template", "save", "quote",
            "--subject", "Quotation {{ref}}",
            "--body", "Dear {{name}}, attached is quote {{ref}} for {{project}}.",
            "--json",
        ]))
        tpls = R.templates_load()
        self.assertIn("quote", tpls)
        rendered = R.template_render(tpls["quote"], {"ref": "QT-26-001", "name": "Jane"})
        self.assertEqual(rendered["subject"], "Quotation QT-26-001")
        self.assertIn("Dear Jane", rendered["body"])
        # Unfilled placeholder stays intact so Glintmail's pre-send check catches it
        self.assertIn("{{project}}", rendered["body"])
        R.cmd_template(R.parser().parse_args(["template", "delete", "quote", "--json"]))
        self.assertNotIn("quote", R.templates_load())

    def test_classify_error_codes_and_json_cli_error(self):
        self.assertEqual(R.classify_error("Sign-in failed."), ("AUTH_FAILED", 3))
        self.assertEqual(R.classify_error("No template named 'foo'."), ("NOT_FOUND", 4))
        self.assertEqual(R.classify_error("Draft was already sent."), ("ALREADY_SENT", 6))
        self.assertEqual(R.classify_error("glintmail send is not allowed. Turn on Send."), ("ACCESS_DENIED", 8))

        buf = io.StringIO()
        with self.assertRaises(SystemExit) as cm, redirect_stdout(buf):
            R.main(["template", "show", "missing_tpl", "--json"])
        self.assertEqual(cm.exception.code, 4)
        payload = json.loads(buf.getvalue())
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["error"]["code"], "NOT_FOUND")

    def test_on_new_mail_hook_receives_json_without_secrets(self):
        out_file = os.path.join(self.td.name, "hook_out.json")
        script = (
            "import json, os, sys; "
            "d = json.load(sys.stdin); "
            "d['has_pw_env'] = any('PASSWORD' in k.upper() for k in os.environ); "
            f"open({out_file!r}, 'w').write(json.dumps(d))"
        )
        old_pw = os.environ.get("EXMAIL_PASSWORD")
        os.environ["EXMAIL_PASSWORD"] = "super-secret-test"
        try:
            ok = R.fire_new_mail_hook([{"id": "inbox:99", "subject": "Hello"}], hook=[sys.executable, "-c", script])
            self.assertTrue(ok)
            for _ in range(40):
                if os.path.exists(out_file):
                    break
                time.sleep(0.05)
            self.assertTrue(os.path.exists(out_file))
            got = json.load(open(out_file, encoding="utf-8"))
            self.assertEqual(got["event"], "new_mail")
            self.assertEqual(got["messages"][0]["id"], "inbox:99")
            self.assertFalse(got["has_pw_env"])
        finally:
            if old_pw is None:
                os.environ.pop("EXMAIL_PASSWORD", None)
            else:
                os.environ["EXMAIL_PASSWORD"] = old_pw


if __name__ == "__main__":
    unittest.main()
