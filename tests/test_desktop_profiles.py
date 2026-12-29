"""Desktop profile isolation and persistent reminders, using the demo index only."""
import os
import sys
import time
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(__file__))
from test_app import A, OwnBackend

R = A.R


class Profiles(OwnBackend):
    def test_switch_never_retargets_a_live_backend(self):
        b = self.b
        sessions = ("m", "dm", "sync_m", "pre_m", "body_m")
        original = [object() for _ in sessions]
        for key, value in zip(sessions, original):
            setattr(b, key, value)
        db, cfg = b.c, R.CFG
        target = dict(name="second", active=False, config=__file__)
        try:
            b.demo = False
            with patch.object(R, "list_accounts", return_value=[target]), patch.object(A.subprocess, "Popen") as spawn:
                with self.assertRaises(A.ApiError):
                    b.api_switch_account({"name": "missing"})
                spawn.assert_not_called()
                b.api_switch_account({"name": "second"})
                env = spawn.call_args.kwargs["env"]
                self.assertEqual(env["GLINTMAIL_ACCOUNT"], "second")
                self.assertNotIn("GLINTMAIL_CONFIG", env)
                self.assertNotIn("GLINTMAIL_APP_TOKEN", env)
                self.assertIs(R.CFG, cfg)
                self.assertIs(b.c, db)
                self.assertEqual(original, [getattr(b, k) for k in sessions])
        finally:
            b.demo = True
            for key in sessions:
                setattr(b, key, None)

    def test_reminders_hide_return_and_survive_polling(self):
        b = self.b
        inbox = {"folder": "inbox", "watch_inbox": True}
        key = b.api_list(inbox)["rows"][0]["id"]
        at = int(time.time()) + 600
        b.api_snooze({"id": key, "at": at})
        page = b.api_list(inbox)
        self.assertNotIn(key, [r["id"] for r in page["rows"]])
        self.assertIn("inbox_stamp", page)
        self.assertFalse(b.api_snoozed({})["due"])
        b.c.execute("update snoozed set wake_at=1")
        b.c.commit()
        for _ in range(2):
            self.assertEqual(b.api_status({})["reminders"][0]["id"], key)
        self.assertIn(key, [r["id"] for r in b.api_list(inbox)["rows"]])
        self.assertTrue(b.api_snooze({"cancel": key})["found"])
        self.assertEqual(b.api_status({})["reminders"], [])
        b.api_snooze({"id": key, "at": at, "followup": True})
        self.assertIn(key, [r["id"] for r in b.api_list(inbox)["rows"]])
