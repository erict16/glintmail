"""Tests for named multi-account profiles (`glintmail accounts` and `--account`)."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail as R  # noqa: E402


class MultiAccounts(unittest.TestCase):
    def test_add_list_switch_remove_accounts(self):
        with tempfile.TemporaryDirectory() as td:
            old_cfg = R.CFG
            try:
                # A copy also preserves unrelated empty Windows environment values
                # that patch.dict would erase when restoring the process environment.
                with mock.patch.object(os, "environ", dict(os.environ, HOME=td, USERPROFILE=td)):
                    os.environ.pop("GLINTMAIL_CONFIG", None)
                    os.environ.pop("GLINTMAIL_ACCOUNT", None)
                    self.assertEqual(os.path.realpath(os.path.expanduser("~")), os.path.realpath(td))
                    # Add "work" profile
                    a = R.parser().parse_args(["accounts", "--add", "work", "--json"])
                    R.cmd_accounts(a)
                    self.assertEqual(R.active_account(), "work")
                    rows = R.list_accounts()
                    names = [r["name"] for r in rows]
                    self.assertIn("default", names)
                    self.assertIn("work", names)
                    self.assertTrue(next(r for r in rows if r["name"] == "work")["active"])
                    # Switch back to default
                    R.cmd_accounts(R.parser().parse_args(["accounts", "--use", "default", "--json"]))
                    self.assertEqual(R.active_account(), "default")
                    # Remove work
                    R.cmd_accounts(R.parser().parse_args(["accounts", "--remove", "work", "--yes", "--json"]))
                    self.assertNotIn("work", [r["name"] for r in R.list_accounts()])
            finally:
                R.CFG = old_cfg


if __name__ == "__main__":
    unittest.main()
