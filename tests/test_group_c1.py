"""Offline tests for the 0.11 group C1 fixes: mail list, selection and search (demo mode, no network)."""
import json, os, shutil, subprocess, sys, time, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail_app as A  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
NODE = shutil.which("node")


class Paging(unittest.TestCase):
    """Search and folders give their results a page at a time, so nothing past the first page is out of reach."""

    @classmethod
    def setUpClass(cls):
        cls.cfg = A.R.CFG                       # demo mode swaps the config; the CLI tests need it back
        cls.b = A.Backend(demo=True, demo_lang="en")
        inbox = A.R.CFG.folders["inbox"]
        now = int(time.time()) - 10 * 86400
        for k in range(620):
            raw = A.demo_message("inbox", now - k * 60, ("Paging Tester", "pager@example.org"),
                                 [("You", "you@example.com")], [], "Quotation %03d" % k,
                                 "Hello,\n\nquotation number %d attached.\n" % k, [],
                                 A.make_msgid(domain="example.org"), None, None)
            cls.b.demo_insert(inbox, raw, now - k * 60, 1, 0)

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        A.R.CFG = cls.cfg

    def pages(self, name, args, size):
        out, offset = [], 0
        while True:
            r = getattr(self.b, "api_" + name)(dict(args, limit=size, offset=offset))
            out += r["rows"]
            offset += len(r["rows"])
            if not r["more"]:
                return out

    def test_search_pages_reach_every_match(self):
        first = self.b.api_search({"q": "quotation"})
        self.assertEqual(len(first["rows"]), 200)
        self.assertTrue(first["more"])
        rows = self.pages("search", {"q": "quotation"}, 150)
        ids = [r["id"] for r in rows]
        self.assertEqual(len(ids), len(set(ids)))           # no mail twice across pages
        self.assertGreaterEqual(len(ids), 620)
        self.assertEqual(sorted((r["ts"] for r in rows), reverse=True), [r["ts"] for r in rows])

    def test_search_offset_and_limit(self):
        a = self.b.api_search({"q": "quotation", "limit": 50})["rows"]
        b = self.b.api_search({"q": "quotation", "limit": 50, "offset": 50})["rows"]
        both = self.b.api_search({"q": "quotation", "limit": 100})["rows"]
        self.assertEqual([r["id"] for r in a + b], [r["id"] for r in both])
        self.assertEqual(len(self.b.api_search({"q": "quotation", "limit": 10 ** 6})["rows"]), 500)
        self.assertFalse(self.b.api_search({"q": "quotation", "offset": 10 ** 6})["more"])
        self.assertEqual(self.b.api_search({"q": ""}), {"rows": [], "more": False})

    def test_short_and_operator_search_pages(self):
        rows = self.pages("search", {"q": "from:pager@example.org"}, 200)
        self.assertEqual(len(rows), 620)
        rows = self.pages("search", {"q": "qu"}, 300)       # a short word goes through LIKE, not the index
        self.assertGreaterEqual(len(rows), 620)

    def test_folder_pages_cover_a_long_list(self):
        """A quiet refresh of 600+ rows asks in pages of 500: together they give every row once."""
        r = self.b.api_list({"folder": "inbox", "limit": 5000})
        self.assertEqual(len(r["rows"]), 500)
        self.assertTrue(r["more"])
        rows = self.pages("list", {"folder": "inbox"}, 500)
        self.assertEqual(len(rows), len({x["id"] for x in rows}))
        self.assertGreater(len(rows), 620)


@unittest.skipUnless(NODE, "node is not installed")
class ListLogic(unittest.TestCase):
    """The pure parts of app/app.js, run in node."""

    def js(self, code):
        with open(os.path.join(ROOT, "app", "app.js"), encoding="utf-8") as f:
            src = f.read()
        start, end = src.index("// ---- C1 pure: start"), src.index("// ---- C1 pure: end")
        out = subprocess.run([NODE, "-e", src[start:end] + "\nconsole.log(JSON.stringify((() => {" + code + "})()));"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_search_terms(self):
        self.assertEqual(self.js('return searchTerms(\'from:anna "price list" 报价 is:unread has:file to:"x y" in:sent\');'),
                         ["price list", "报价"])
        self.assertEqual(self.js("return searchTerms('  ');"), [])
        self.assertEqual(self.js("return searchTerms('a ab abc');"), ["abc", "ab", "a"])
        # #118: dates and left-out words are not marked; a date-looking word without a date is
        self.assertEqual(self.js("return searchTerms('price since:2026-11-01 before:2026-12 until:2026 -spam -\\\"x y\\\" since:soon');"),
                         ["since:soon", "price"])

    def test_split_hits(self):
        r = self.js("return splitHits('Price list and PRICE', termsRe(['price']));")
        self.assertEqual(r, [["", "Price"], [" list and ", "PRICE"], ["", ""]])
        r = self.js("return splitHits('请确认报价单的报价', termsRe(['报价']));")
        self.assertEqual(r, [["请确认", "报价"], ["单的", "报价"], ["", ""]])
        self.assertEqual(self.js("return splitHits('a.b*c', termsRe(['.b*']));"), [["a", ".b*"], ["c", ""]])
        self.assertIsNone(self.js("return termsRe([]);"))

    def test_highlight_escapes(self):
        self.assertEqual(self.js("return hlText('<b>Tom & 报价</b>', termsRe(['tom', '报价']));"),
                         "&lt;b&gt;<mark>Tom</mark> &amp; <mark>报价</mark>&lt;/b&gt;")
        self.assertEqual(self.js("return hlText('a <x>', null);"), "a &lt;x&gt;")

    def test_frame_keys_stay_in_the_mail(self):
        stay = self.js("""return [
          {key: 'ArrowDown'}, {key: 'ArrowUp'}, {key: ' '}, {key: 'PageDown'}, {key: 'End'},
          {key: 'a', metaKey: true}, {key: 'a', ctrlKey: true}, {key: 'c', metaKey: true},
          {key: 'j'}, {key: 'k'}, {key: 'e'}, {key: '#'}, {key: 'Escape'}, {key: 'k', metaKey: true}, {key: 'ArrowLeft'},
        ].map(frameKey);""")
        self.assertEqual(stay, ["down", "up", "page", "page", "end", "keep", "keep", "keep",
                                None, None, None, None, None, None, "keep"])

    def test_next_after_move(self):
        rows = "[{id:'a'},{id:'b'},{id:'c'},{id:'d'},{id:'e'}]"
        self.assertEqual(self.js("return nextAfter(%s, ['c'], 'c');" % rows), "d")
        self.assertEqual(self.js("return nextAfter(%s, ['e'], 'e');" % rows), "d")
        self.assertIsNone(self.js("return nextAfter(%s, ['b'], 'a');" % rows))      # the open mail did not move
        self.assertEqual(self.js("return nextAfter(%s, ['b','c','d'], null);" % rows), "e")
        self.assertEqual(self.js("return nextAfter(%s, ['d','e'], null);" % rows), "c")
        self.assertIsNone(self.js("return nextAfter([{id:'a'}], ['a'], 'a');"))

    def test_scroll_anchor(self):
        """After a refresh the row that was under the eye keeps its place, even when rows above it came or went."""
        r = self.js("return anchorShift({id: 'c', off: 12}, ['x', 'a', 'b', 'c', 'd'], {x: 0, a: 80, b: 160, c: 240, d: 320});")
        self.assertEqual(r, 228)
        r = self.js("return anchorShift({id: 'gone', after: ['d'], off: 5}, ['a', 'd'], {a: 0, d: 80});")
        self.assertEqual(r, 75)
        self.assertIsNone(self.js("return anchorShift(null, ['a'], {a: 0});"))


if __name__ == "__main__":
    unittest.main()


class SearchDatesAndLeaveOut(unittest.TestCase):
    """#118: the app's search box takes since: / after: / before: / until: and -word."""

    @classmethod
    def setUpClass(cls):
        import datetime as dt
        cls.cfg = A.R.CFG
        cls.b = A.Backend(demo=True, demo_lang="en")
        inbox = A.R.CFG.folders["inbox"]
        for subj, day, body in (("Zorblax alpha", (2026, 10, 5), "first order"),
                                ("Zorblax beta", (2026, 11, 10), "the weekly news letter, newsletter"),
                                ("Zorblax gamma", (2026, 11, 20), "zz is the code")):
            ts = int(dt.datetime(*day, 12, tzinfo=A.R.CFG.tz).timestamp())
            raw = A.demo_message("inbox", ts, ("Date Tester", "dates@example.org"), [("You", "you@example.com")], [],
                                 subj, "Hello,\n\n%s\n" % body, [], A.make_msgid(domain="example.org"), None, None)
            cls.b.demo_insert(inbox, raw, ts, 1, 0)

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        A.R.CFG = cls.cfg

    def found(self, q):
        return sorted(r["subject"].split()[1] for r in self.b.api_search({"q": q})["rows"] if "Zorblax" in r["subject"])

    def test_dates(self):
        self.assertEqual(self.found("zorblax since:2026-11-01"), ["beta", "gamma"])
        self.assertEqual(self.found("zorblax after:2026/11/01"), ["beta", "gamma"])
        self.assertEqual(self.found("zorblax before:2026-11-10"), ["alpha"])         # not on the day itself
        self.assertEqual(self.found("zorblax until:2026-11-10"), ["alpha", "beta"])  # with the day
        self.assertEqual(self.found("zorblax since:2026-11 until:2026-11"), ["beta", "gamma"])
        self.assertEqual(self.found("zorblax until:2026-10"), ["alpha"])
        self.assertEqual(self.found("zorblax before:2026"), [])
        self.assertEqual(self.found("zorblax since:2026"), ["alpha", "beta", "gamma"])

    def test_dates_alone_are_a_search(self):
        self.assertIn("gamma", self.found("since:2026-11-15 until:2026-11-25"))

    def test_a_wrong_date_is_a_word(self):
        self.assertEqual(self.found("zorblax since:2026-13-01"), [])
        self.assertEqual(self.found("zorblax since:soon"), [])

    def test_leave_out_words(self):
        self.assertEqual(self.found("zorblax -newsletter"), ["alpha", "gamma"])
        self.assertEqual(self.found('zorblax -"weekly news"'), ["alpha", "gamma"])
        self.assertEqual(self.found("zorblax -zz"), ["alpha", "beta"])                 # a short word
        self.assertEqual(self.found("zorblax -newsletter -order"), ["gamma"])
        self.assertNotIn("beta", self.found("-newsletter"))
        self.assertEqual(self.found("zorblax -"), ["alpha", "beta", "gamma"])          # a lone dash is no word

    def test_search_day(self):
        self.assertEqual(A.search_day("2026-11-16"), "2026-11-16")
        self.assertEqual(A.search_day("2026.1.5"), "2026-01-05")
        self.assertEqual(A.search_day("2026-02", end=True), "2026-02-28")
        self.assertEqual(A.search_day("2026", end=True), "2026-12-31")
        for bad in ("", "2026-13", "2026-02-30", "26-11-16", "1900-01-01", "2026-11-16x"):
            self.assertIsNone(A.search_day(bad), bad)
