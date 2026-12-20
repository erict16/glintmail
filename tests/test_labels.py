"""Labels: kept in the index by Message-ID, shared by the command line and the app, found with label:NAME."""
import json, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glintmail  # noqa: E402
from test_glintmail import ListMarkMove  # noqa: E402


class Labels(ListMarkMove):
    def test_label_add_search_and_remove(self):
        out, _ = self.run_cmd("label", "inbox:1", "inbox:3", "--add", "Quotes")
        self.assertIn("2 mails", out)
        out, _ = self.run_cmd("search", "label:quotes", "--no-sync", "--json")
        self.assertEqual(sorted(r["id"] for r in json.loads(out)), ["inbox:1", "inbox:3"])
        self.assertEqual(json.loads(out)[0]["labels"], ["Quotes"])
        out, _ = self.run_cmd("list", "--label", "Quotes", "--no-sync")
        self.assertIn("#Quotes", out)
        self.run_cmd("label", "inbox:1", "--remove", "quotes")
        out, _ = self.run_cmd("search", "--label", "Quotes", "--no-sync", "--json")
        self.assertEqual([r["id"] for r in json.loads(out)], ["inbox:3"])

    def test_labels_list_rename_recolour_delete(self):
        self.run_cmd("labels", "--new", "客户", "--color", "teal")
        self.run_cmd("label", "inbox:2", "--add", "客户")
        ls = json.loads(self.run_cmd("labels", "--json")[0])
        self.assertEqual(ls, [{"name": "客户", "color": "teal", "count": 1}])
        self.run_cmd("labels", "--rename", "客户", "Customers")
        out, _ = self.run_cmd("search", "label:Customers", "--no-sync", "--json")
        self.assertEqual([r["id"] for r in json.loads(out)], ["inbox:2"])
        self.run_cmd("labels", "--delete", "Customers")
        self.assertEqual(json.loads(self.run_cmd("labels", "--json")[0]), [])
        # the mail itself stays
        self.assertTrue(self.c.execute("select 1 from msgs where uid=2").fetchone())

    def test_a_label_stays_on_a_mail_that_moves(self):
        self.run_cmd("label", "inbox:2", "--add", "Later")
        # the index row is gone and a new one comes in another folder, same Message-ID
        self.c.execute("delete from msgs where folder='INBOX' and uid=2")
        self.add("其他文件夹", 9, "Hoa <hoa@partner.vn>", "Drawing")
        self.c.execute("update msgs set msgid='<2@x>' where uid=9")
        self.c.commit()
        out, _ = self.run_cmd("search", "label:Later", "--no-sync", "--json")
        self.assertEqual(len(json.loads(out)), 1)

    def test_a_mail_without_message_id_can_be_labelled(self):
        self.c.execute("update msgs set msgid='' where uid=1")
        self.c.commit()
        self.run_cmd("label", "inbox:1", "--add", "Odd")
        out, _ = self.run_cmd("search", "label:Odd", "--no-sync", "--json")
        self.assertEqual([r["id"] for r in json.loads(out)], ["inbox:1"])

    def test_refusals(self):
        with self.assertRaises(SystemExit):
            self.run_cmd("label", "inbox:1")
        with self.assertRaises(SystemExit):
            self.run_cmd("label", "inbox:1", "--add", "   ")
        with self.assertRaises(SystemExit):
            self.run_cmd("label", "inbox:77", "--add", "X")
        self.run_cmd("labels", "--new", "A")
        self.run_cmd("labels", "--new", "B")
        with self.assertRaises(SystemExit):
            self.run_cmd("labels", "--rename", "A", "b")

    def test_new_labels_take_turns_through_the_colours(self):
        for n in "ABC":
            glintmail.label_make(self.c, n)
        self.assertEqual([x["color"] for x in glintmail.labels_all(self.c)], list(glintmail.LABEL_COLORS[:3]))
        self.assertEqual(glintmail.label_make(self.c, "a"), "A")       # any case finds it


if __name__ == "__main__":
    unittest.main()
