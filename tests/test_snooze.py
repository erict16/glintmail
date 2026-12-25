"""Tests for local Snooze and no-reply Follow-up reminders."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail as R  # noqa: E402


class SnoozeAndFollowup(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.old_cfg = R.CFG
        R.CFG = R.Cfg({**R.DEFAULTS, "user": "me@example.com", "data_dir": self.td.name})
        self.c = R.db()
        self.c.execute(
            "insert into msgs (folder, uid, uidv, msgid, irt, subject, frm, ts) "
            "values ('INBOX', 1, 1, '<m1@ex>', '', 'Quote follow-up', 'Client <client@ex.com>', 1000)"
        )
        self.c.execute(
            "insert into msgs (folder, uid, uidv, msgid, irt, subject, frm, ts) "
            "values ('Sent Messages', 2, 1, '<m2@ex>', '', 'Proposal sent', 'Me <me@example.com>', 1000)"
        )
        self.c.commit()

    def tearDown(self):
        self.c.close()
        R.CFG = self.old_cfg
        self.td.cleanup()

    def test_parse_wake_time_relative_and_iso(self):
        t0 = 1700000000
        self.assertEqual(R.parse_wake_time("3h", now=t0), t0 + 10800)
        self.assertEqual(R.parse_wake_time("30m", now=t0), t0 + 1800)
        self.assertEqual(R.parse_wake_time("2d", now=t0), t0 + 172800)
        self.assertGreater(R.parse_wake_time("tomorrow 9am", now=t0), t0)
        self.assertGreater(R.parse_wake_time("next week", now=t0), t0)

    def test_snooze_add_list_due_and_cancel(self):
        R.snooze_add(self.c, "inbox:1", 2000, mode="snooze", now=1000)
        self.assertEqual(len(R.snooze_list(self.c)), 1)
        self.assertEqual(R.snooze_pop_due(self.c, now=1500), [])
        due = R.snooze_pop_due(self.c, now=2000)
        self.assertEqual([x["id"] for x in due], ["inbox:1"])
        self.assertEqual(R.snooze_list(self.c), [])

    def test_followup_fires_only_when_no_reply_arrived(self):
        # Case 1: no reply -> fires
        R.snooze_add(self.c, "sent:2", 2000, mode="followup", now=1000)
        due = R.snooze_pop_due(self.c, now=2000)
        self.assertEqual([x["id"] for x in due], ["sent:2"])

        # Case 2: reply from client arrived at ts=1500 -> suppressed
        R.snooze_add(self.c, "sent:2", 2000, mode="followup", now=1000)
        self.c.execute(
            "insert into msgs (folder, uid, uidv, msgid, irt, subject, frm, ts) "
            "values ('INBOX', 3, 1, '<m3@ex>', '<m2@ex>', 'Re: Proposal sent', 'Client <client@ex.com>', 1500)"
        )
        self.c.commit()
        due2 = R.snooze_pop_due(self.c, now=2000)
        self.assertEqual(due2, [])


if __name__ == "__main__":
    unittest.main()
