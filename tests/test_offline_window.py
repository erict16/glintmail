"""#227: how far back mail stays on this computer. Old text and cached copies go, headers and drafts stay, a longer
window brings the text back, and an older mail opened offline says why it can't be read."""
import argparse, contextlib, io, json, os, sys, tempfile, time, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import glintmail as R  # noqa: E402
import glintmail_app as A  # noqa: E402

DAY = 86400


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp, old = tmp.name, R.CFG
        self.addCleanup(lambda: setattr(R, "CFG", old))
        d = json.loads(json.dumps(R.DEFAULTS))
        d.update(data_dir=os.path.join(self.tmp, "data"), user="me@example.com")
        R.CFG = R.Cfg(d)
        self.c = R.db()
        self.addCleanup(lambda: self.c.close())

    def keep(self, v):
        R.CFG.d["keep_offline"] = v

    def add(self, uid, days, folder="INBOX", body="secret words", has=1):
        ts = int(time.time() - days * DAY) if days is not None else 0
        cur = self.c.execute("insert into msgs(folder,uidv,uid,msgid,irt,refs,ts,frm,to_,cc,subject,atts,body,seen,flagged,"
                             "answered,size,has_body) values(?,1,?,?,'','',?,'jane@example.com','','',?,'',?,1,0,0,10,?)",
                             (folder, uid, "<%s-%d>" % (folder, uid), ts, "Quote %d" % uid, body if has else "", has))
        self.c.execute("insert into fts(rowid,subject,frm,to_,atts,body) values(?,?,'jane@example.com','','',?)",
                       (cur.lastrowid, "Quote %d" % uid, body if has else ""))
        self.c.commit()

    def find(self, word):
        ns = argparse.Namespace(**dict.fromkeys(("folder", "from_", "to", "since", "until", "unread", "starred", "att", "label"),
                                                None), limit=50)
        return sorted(r["uid"] for r in R.search_rows(self.c, [word], ns))

    def cached(self, folder, uid, age=2 * 3600, light=False):
        p = (R.light_path if light else R.cache_path)(folder, 1, uid)
        R.cache_put(p, b"Subject: x\r\n\r\nbody")
        os.utime(p, (time.time() - age,) * 2)
        return p


class Window(Base):
    def test_everything_is_the_default_and_an_unknown_value_never_drops_mail(self):
        self.add(1, 4000)
        for v in ("all", None, "10y", 5, ["1w"], {}):
            self.keep(v)
            self.assertEqual(R.offline_since(), 0)
            self.assertEqual(R.drop_old_copies(self.c), 0)
        self.assertEqual(self.find("secret"), [1])

    def test_a_shorter_window_drops_text_and_files_but_keeps_headers_drafts_and_undated_mail(self):
        self.add(1, 10); self.add(2, 800); self.add(3, 800, R.CFG.folders["drafts"]); self.add(4, None)
        new, old, light = self.cached("INBOX", 1), self.cached("INBOX", 2), self.cached("INBOX", 2, light=True)
        draft = self.cached(R.CFG.folders["drafts"], 3)
        self.keep("1y")
        self.assertEqual(R.drop_old_copies(self.c), 1)
        self.assertEqual(self.find("secret"), [1, 3, 4])
        self.assertEqual(self.find("Quote"), [1, 2, 3, 4])
        self.assertEqual([os.path.exists(p) for p in (new, old, light, draft)], [True, False, False, True])
        self.assertEqual(R.missing_bodies(self.c), (0, 1))

    def test_a_mail_on_screen_keeps_its_copy(self):
        self.add(2, 800)
        p = self.cached("INBOX", 2, age=60)
        self.keep("1y")
        R.drop_old_copies(self.c)
        self.assertTrue(os.path.exists(p))

    def test_copies_of_moved_or_deleted_mail_go_too(self):
        self.add(1, 10)
        kept, gone, light = self.cached("INBOX", 1), self.cached("INBOX", 7), self.cached("Moved", 8, light=True)
        fresh = self.cached("INBOX", 9, age=60)         # just written: its mail may not be in the index yet
        there = lambda: [os.path.exists(p) for p in (kept, gone, light, fresh)]     # noqa: E731
        self.keep("all")
        R.drop_old_copies(self.c)
        self.assertEqual(there(), [True] * 4)
        self.keep("1m")
        self.assertEqual(R.drop_old_copies(self.c), 0)
        self.assertEqual(there(), [True, False, False, True])

    def test_many_go_and_the_index_gets_smaller(self):
        was = self.many()
        self.keep("6m")
        self.assertEqual(R.drop_old_copies(self.c), 1200)
        self.assertLess(self.pages(), was / 2)

    def many(self, words=400):
        for k in range(1, 1201):
            self.c.execute("insert into msgs(folder,uidv,uid,ts,subject,body,has_body) values('INBOX',1,?,?,'s',?,1)",
                           (k, int(time.time() - 900 * DAY), "%d " % k + "text " * words))
        self.c.commit()
        return self.pages()

    def pages(self):
        return self.c.execute("pragma page_count").fetchone()[0]

    def owed(self):
        return self.c.execute("select count(*) from meta where k='shrink'").fetchone()[0]

    def test_the_index_shrinks_later_when_somebody_was_at_it(self):
        was = self.many()
        self.keep("6m")
        busy = R.db()
        self.addCleanup(busy.close)
        real = R.drop_old_files

        def then_busy(*a):              # another program starts to write just before the index is made smaller
            real(*a)
            busy.execute("begin immediate")
        with mock.patch.object(R, "drop_old_files", then_busy):
            self.assertEqual(R.drop_old_copies(self.c), 1200)
        self.assertGreater(self.pages(), was / 2)
        self.assertEqual(self.owed(), 1)
        busy.rollback()
        self.assertEqual(R.drop_old_copies(self.c), 0)      # nothing more to drop, but the room goes back
        self.assertLess(self.pages(), was / 2)
        self.assertEqual(self.owed(), 0)

    def test_the_index_shrinks_after_a_quit_halfway_and_only_when_owed(self):
        was = self.many()
        self.keep("6m")
        with mock.patch.object(R, "drop_old_files", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            R.drop_old_copies(self.c)
        self.assertEqual(self.owed(), 1)
        R.drop_old_copies(self.c)
        small = self.pages()
        self.assertLess(small, was / 2)
        said = []
        self.c.set_trace_callback(said.append)
        R.drop_old_copies(self.c)
        self.c.set_trace_callback(None)
        self.assertFalse([s for s in said if "vacuum" in s.lower()])

    def test_an_index_left_empty_by_an_older_version_shrinks(self):
        was = self.many(words=2000)
        self.c.execute("update msgs set body='', has_body=0")
        self.c.commit()
        self.keep("6m")
        self.assertEqual(R.drop_old_copies(self.c), 0)
        self.assertLess(self.pages(), was / 2)

    def test_download_asks_only_for_the_window_and_fills_in_when_it_grows(self):
        self.add(1, 10, has=0); self.add(2, 800, has=0)
        asked = []

        def fetch(folder, uids):
            asked.append(list(uids))
            return {u: b"Subject: x\r\n\r\nfresh text" for u in uids}
        with mock.patch.object(R, "fetch_bodies", fetch):
            self.keep("1y")
            self.assertEqual(R.sync_bodies(self.c, ["INBOX"], quiet=True), 1)
            self.assertEqual(R.sync_bodies(self.c, ["INBOX"], quiet=True), 0)
            self.keep("all")
            self.assertEqual(R.sync_bodies(self.c, ["INBOX"], quiet=True), 1)
        self.assertEqual(asked, [[1], [2]])
        self.assertEqual(self.find("fresh"), [1, 2])

    def test_command_line_read_offline_says_why(self):
        self.add(2, 800)
        self.keep("1y")
        with mock.patch.object(R, "session", side_effect=OSError("no route")):
            with self.assertRaises(SystemExit) as e:
                R.mail_raw("INBOX", 2)
            self.assertIn("older than what is kept on this device", str(e.exception.code))
            self.keep("all")
            with self.assertRaises(OSError):
                R.mail_raw("INBOX", 2)


class App(Base):
    def setUp(self):
        super().setUp()
        self.path = os.path.join(self.tmp, "config.json")
        with open(self.path, "w") as f:
            json.dump({"data_dir": R.CFG.home, "user": "me@example.com", "name": "Me"}, f)
        for p in (mock.patch.dict(os.environ, {"GLINTMAIL_CONFIG": self.path}),
                  *(mock.patch.object(A.Backend, k) for k in ("start_sync", "start_bodies", "update_loop", "tidy_loop",
                                                              "sched_loop", "asks_loop"))):
            p.start(); self.addCleanup(p.stop)
        self.b = A.Backend()
        self.addCleanup(self.b.close)

    def test_setting_is_saved_for_this_account_and_the_rest_of_the_file_stays(self):
        self.assertEqual(self.b.api_settings({})["keep_offline"], "all")
        self.b.api_keep_offline({"keep": "2y"})
        with open(self.path) as f:
            self.assertEqual(json.load(f), {"data_dir": R.CFG.home, "user": "me@example.com", "name": "Me", "keep_offline": "2y"})
        self.assertEqual(self.b.api_settings({})["keep_offline"], "2y")
        with self.assertRaises(A.ApiError):
            self.b.api_keep_offline({"keep": "9y"})

    def test_older_mail_is_not_brought_in_ahead_and_offline_says_why(self):
        self.add(1, 10); self.add(2, 800)
        self.b.api_keep_offline({"keep": "1y"})
        with mock.patch.object(A.Backend, "prefetch_loop"):
            self.b.prefetch(self.b.q("select * from msgs"))
        self.assertEqual([k[2] for k in self.b.pre], [1])
        with mock.patch.object(self.b, "imap", side_effect=OSError("down")):
            with self.assertRaises(A.ApiError) as e:
                self.b.api_message({"id": "inbox:2"})
            self.assertEqual(str(e.exception), A.NOT_KEPT_MSG)
            with self.assertRaises(OSError):
                self.b.api_message({"id": "inbox:1"})

    def test_search_says_from_when_text_is_searched(self):
        self.add(1, 10); self.add(2, 800, has=0)
        self.assertNotIn("text_since", self.b.api_search({"q": "Quote"}))
        self.b.api_keep_offline({"keep": "1y"})
        r = self.b.api_search({"q": "Quote"})
        self.assertAlmostEqual(r["text_since"], time.time() - 365 * DAY, delta=60)
        self.assertEqual(len(r["rows"]), 2)

    def test_background_download_applies_the_window(self):
        self.add(1, 10, has=0); self.add(2, 800); self.add(3, 800, has=0)
        self.b.api_keep_offline({"keep": "1y"})
        self.b.BODY_PAUSE = self.b.BODY_QUIET = 0
        asked = []

        def fetch(folder, uids):
            asked.extend(uids)
            return {u: b"Subject: x\r\n\r\nfresh text" for u in uids}
        with mock.patch.object(self.b, "body_fetch", fetch), mock.patch.object(self.b, "fill_atts_now"), \
                contextlib.redirect_stderr(io.StringIO()):
            self.b.fetch_bodies_now(self.c)
            self.assertEqual(asked, [1])
            self.assertEqual(self.find("secret"), [])
            self.b.api_keep_offline({"keep": "all"})
            self.b.fetch_bodies_now(self.c)
        self.assertEqual(asked, [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
