"""Offline tests of 0.13.2: drafts open without waiting (#152), drag-out on the Mac (#151), many files
folded (#150), wide tables in compose (#153), the To line (#155)."""
import email, os, re, sys, unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
import glintmail as R  # noqa: E402
import glintmail_app as A  # noqa: E402
from test_group_b import DemoBackend, compose, outlook_mail  # noqa: E402

APP = os.path.join(os.path.dirname(A.__file__), "app")


def read(name):
    with open(os.path.join(APP, name), encoding="utf-8") as f:
        return f.read()


def draft_with_files(n=4):
    m = email.message.EmailMessage()
    m["From"] = "me@example.com"
    m["To"] = "pat@example.com"
    m["Subject"] = "Invoices"
    m["Message-ID"] = "<agent-draft-1@example.com>"
    m.set_content("see the invoices")
    m.add_alternative("<p>see the <b>invoices</b></p>", subtype="html")
    for k in range(n):
        m.add_attachment(b"%PDF-1.4 " + bytes([k]) * 4000, "application", "pdf", filename="INV-%d.pdf" % k)
    return m.as_bytes(policy=R.OUT_POLICY)


class DraftOpens(DemoBackend):
    """#152: a draft the agent saved keeps its files once; a reply's quote never holds the editor up."""

    def uploads(self):
        root = os.path.join(R.CFG.home, "uploads")
        return sorted(os.listdir(root)) if os.path.isdir(root) else []

    def test_files_of_a_draft_are_written_once(self):
        i = self.add_mail(draft_with_files(), R.CFG.folders["drafts"])
        first = self.b.api_compose({"mode": "draft", "id": i})
        self.assertEqual([x["name"] for x in first["atts"]], ["INV-%d.pdf" % k for k in range(4)])
        dirs = self.uploads()
        self.assertEqual(len(dirs), 4)
        when = [os.path.getmtime(x["path"]) for x in first["atts"]]
        again = self.b.api_compose({"mode": "draft", "id": i})
        self.assertEqual([x["path"] for x in again["atts"]], [x["path"] for x in first["atts"]])
        self.assertEqual(self.uploads(), dirs)                                   # nothing new on disk
        self.assertEqual([os.path.getmtime(x["path"]) for x in again["atts"]], when)
        for x in again["atts"]:
            with open(x["path"], "rb") as f:
                self.assertEqual(len(f.read()), x["size"])

    def test_a_file_cleaned_away_is_written_again(self):
        i = self.add_mail(draft_with_files(2), R.CFG.folders["drafts"])
        first = self.b.api_compose({"mode": "draft", "id": i})
        os.remove(first["atts"][1]["path"])
        again = self.b.api_compose({"mode": "draft", "id": i})
        self.assertTrue(all(os.path.isfile(x["path"]) for x in again["atts"]))

    def test_same_name_twice_stays_two_files(self):
        m = email.message_from_bytes(draft_with_files(0), policy=R.OUT_POLICY)
        for data in (b"one", b"two"):
            m.add_attachment(data, "text", "plain", filename="note.txt")
        i = self.add_mail(m.as_bytes(policy=R.OUT_POLICY), R.CFG.folders["drafts"])
        atts = self.b.api_compose({"mode": "draft", "id": i})["atts"]
        self.assertEqual(len({x["path"] for x in atts}), 2)
        got = []
        for x in atts:
            with open(x["path"], "rb") as f:
                got.append(f.read())
        self.assertEqual(sorted(got), [b"one", b"two"])

    def reply_draft(self):
        orig = self.add_mail(outlook_mail())
        c = self.b.api_compose({"mode": "reply", "id": orig})
        a = compose(self.b, mode="reply", orig=orig, atts=c["atts"], html="<div>Noted</div>")
        a["replace"] = self.b.api_save_draft(dict(a))["id"]
        return orig, a

    def test_quote_of_an_original_on_the_server_comes_after(self):
        orig, a = self.reply_draft()
        self.patch(self.b, "on_disk", lambda i: i != orig)
        c = self.b.api_compose({"mode": "draft", "id": a["replace"]})
        self.assertTrue(c["quote_later"])
        self.assertEqual(c["quote"], "")
        self.assertEqual(c["orig"], orig)
        q = self.b.api_compose_quote({"replace": c["replace"], "orig": c["orig"], "orig_mid": c.get("orig_mid"), "mode": c["mode"]})
        self.assertIn("From: Linh", q["quote"])
        self.assertEqual(q["orig"], orig)

    def test_quote_of_an_original_on_disk_comes_at_once(self):
        orig, a = self.reply_draft()
        c = self.b.api_compose({"mode": "draft", "id": a["replace"]})
        self.assertNotIn("quote_later", c)
        self.assertIn("From: Linh", c["quote"])

    def test_compose_quote_takes_only_what_it_needs(self):
        self.assertEqual(self.b.api_compose_quote({}), {})
        self.assertEqual(self.b.api_compose_quote({"orig": "INBOX:999", "replace": 5}), {})
        self.assertEqual(self.b.api_compose_quote({"orig": "nonsense", "replace": "Drafts:999"}), {})

    def test_drafts_are_fetched_ahead_whole(self):
        self.patch(self.b, "demo", False)
        self.b.pre_thread = SimpleNamespace(is_alive=lambda: True)     # no thread: only the line is looked at
        big = A.Backend.DRAFT_MAX + 1
        rows = [{"folder": "Drafts", "uidv": 1, "uid": u, "size": s, "ts": 1} for u, s in ((1, 3 * R.LIGHT_MIN), (2, big))]
        self.b.prefetch(rows, whole=True)
        self.assertEqual([x[4] for x in self.b.pre], [True, False])   # too big for a whole fetch: light, as before
        self.b.pre.clear()
        self.b.prefetch(rows)
        self.assertEqual([x[4] for x in self.b.pre], [False, False])


class DragOut(unittest.TestCase):
    """#151: an attachment dragged out of the Mac app is never taken as a drop by the app itself."""

    def test_copy_outside_the_app_only(self):
        self.assertEqual(A.drag_mask(0), 1)     # NSDraggingContextOutsideApplication: copy
        self.assertEqual(A.drag_mask(1), 0)     # NSDraggingContextWithinApplication: none

    def test_the_page_ignores_its_own_drag(self):
        js = read("app.js")
        self.assertIn("const hasFiles = (e) => !dragOut && filesIn(e);", js)
        self.assertIn("window.rdDragEnd = ", js)
        self.assertRegex(js, r'window\.addEventListener\("drop", \(e\) => \{ if \(filesIn\(e\)\) e\.preventDefault\(\)')
        self.assertIn("dragged = false;                    // a drag that ended outside the window", js)
        with open(A.__file__, encoding="utf-8") as f:
            src = f.read()
        self.assertIn("def draggingSession_endedAtPoint_operation_(self, session, point, operation):", src)


class PageLook(unittest.TestCase):
    def test_empty_typing_box_adds_no_line(self):                     # #155
        self.assertIn(".chips input:not(:focus) { min-width: 24px; }", read("style.css"))

    def test_wide_table_scrolls_inside_the_editor(self):              # #153
        css = read("style.css")
        self.assertIn(".editor { overflow-x: auto; overflow-y: hidden; }", css)
        self.assertIn(".editor.wide-x::-webkit-scrollbar-thumb", css)
        self.assertIn('ed.classList.toggle("wide-x"', read("app.js"))

    def test_many_files_fold(self):                                   # #150
        js, css = read("app.js"), read("style.css")
        self.assertIn("const ATT_FOLD = 6, ATT_SHOWN = 4;", js)
        self.assertIn(".atts.folded > .att:nth-child(n+5) { display: none; }", css)   # n+5 = ATT_SHOWN + 1
        self.assertIn('more.setAttribute("aria-expanded"', js)
        self.assertIn('icon("chevrons-down", "small")', js)                     # two chevrons, turned up when open
        self.assertIn(".atts-more.open .i { transform: rotate(180deg); }", css)
        self.assertIn('"chevrons-down": "<path d=\\"m7 6 5 5 5-5\\" /><path d=\\"m7 13 5 5 5-5\\" />"', read("icons.js"))
        self.assertIn('matchMedia("(prefers-reduced-motion: reduce)")', js)

    def test_new_words_in_every_language(self):
        src = read("i18n.js")
        block = src[src.index("const MORE_J_ATTS"):]
        for lang in ("en", "zh-Hans", "zh-Hant", "ja", "ko", "es", "fr", "de"):
            line = re.search(r'"%s": \{(.*)\},' % re.escape(lang), block).group(1)
            for key in ("atts_more", "atts_less", "drag_again"):
                self.assertIn(key + ":", line, (lang, key))
            self.assertEqual(line.count("%s"), 2, lang)


if __name__ == "__main__":
    unittest.main()
