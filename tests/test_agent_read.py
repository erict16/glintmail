"""Offline tests of #116: `thread --full` (one call for a whole conversation) and Markdown reading."""
import contextlib, io, json, os, shutil, sys, tempfile, unittest, unittest.mock

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail  # noqa: E402
from test_glintmail import FakeIMAP  # noqa: E402     (also sets the test config)

SENT = glintmail.CFG.folders["sent"]


def mail(msgid, subject, body, html=False, irt="", att=None):
    """A whole mail as bytes: plain or HTML, with one PDF when att is a file name."""
    head = ("From: Linh <linh@cust.vn>\r\nTo: me@example.com\r\nCc: boss@example.com\r\nSubject: %s\r\n"
            "Date: Mon, 16 Nov 2026 08:10:47 +0800\r\nMessage-ID: %s\r\n%sMIME-Version: 1.0\r\n"
            % (subject, msgid, "In-Reply-To: %s\r\n" % irt if irt else ""))
    part = "Content-Type: text/%s; charset=utf-8\r\n\r\n%s\r\n" % ("html" if html else "plain", body)
    if not att:
        return (head + part).encode()
    return (head + 'Content-Type: multipart/mixed; boundary="B"\r\n\r\n--B\r\n' + part +
            '--B\r\nContent-Type: application/pdf\r\nContent-Disposition: attachment; filename="%s"\r\n'
            "Content-Transfer-Encoding: base64\r\n\r\n%s\r\n--B--\r\n" % (att, "QUFB" * 700)).encode()


ORDER_HTML = ("<html><head><style>p{color:red}</style><script>x()</script></head><body>"
              "<h2>Order 12</h2><p>Dear <b>Eric</b>, please see <a href=\"https://portal.example.com/po?id=12\">"
              "the portal</a>.</p><table><tr><th>Item</th><th>Qty</th></tr><tr><td>OLTC</td><td>2</td></tr></table>"
              "</body></html>")
FIRST = mail("<t1@x>", "Order 12", ORDER_HTML, html=True, att="po.pdf")
SECOND = mail("<t2@x>", "Re: Order 12", "Noted.\r\n\r\nFrom: Linh <linh@cust.vn>\r\nSent: Monday\r\nTo: me\r\n"
              "Subject: Order 12\r\n\r\nold text", irt="<t1@x>")
THIRD = mail("<t3@x>", "Re: Order 12", "Thanks, see you.\r\n\r\nOn Mon, 16 Nov 2026, Me wrote:\r\n> Noted.",
             irt="<t2@x>")


class Server(FakeIMAP):
    """Hands out whole mails by folder and UID, the way imaplib does."""
    def __init__(self, mails):
        super().__init__(["INBOX", SENT])
        self.mails, self.sel = mails, None

    def select(self, name, readonly=True):
        self.sel = name
        return super().select(name, readonly)

    def noop(self):
        return "OK", [b""]

    def uid(self, cmd, *args):
        self.calls.append(("uid", cmd) + args)
        folder = next((f for f in ("INBOX", SENT) if glintmail.q(f) == self.sel), None)
        raw = self.mails.get((folder, int(args[0])))
        if cmd == "FETCH" and args[1] == "(BODY.PEEK[])" and raw:
            return "OK", [(b"1 (UID %s BODY[] {%d}" % (args[0].encode(), len(raw)), raw), b")"]
        return "OK", [None]


class ThreadFull(unittest.TestCase):
    def setUp(self):
        self.old_dir, self.old_imap = glintmail.CFG.d["data_dir"], glintmail.imap
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        self.c = glintmail.db()
        self.server = Server({("INBOX", 3): THIRD})
        self.connections = 0

        def connect(*a, **kw):
            self.connections += 1
            return self.server
        glintmail.imap = connect
        self.add("INBOX", 1, "<t1@x>", "", "Order 12", 1, atts="po.pdf", body="Order 12 Dear Eric")
        self.add(SENT, 2, "<t2@x>", "<t1@x>", "Re: Order 12", 2, body="Noted.")
        self.add("INBOX", 3, "<t3@x>", "<t2@x>", "Re: Order 12", 3, body="Thanks, see you. (indexed)")
        self.add("INBOX", 9, "<other@x>", "", "Something else", 4)
        self.c.commit()
        glintmail.cache_put(glintmail.cache_path("INBOX", 1, 1), FIRST)
        glintmail.cache_put(glintmail.cache_path(SENT, 1, 2), SECOND)

    def tearDown(self):
        self.c.close()
        glintmail.imap = self.old_imap
        shutil.rmtree(glintmail.CFG.d["data_dir"], ignore_errors=True)
        glintmail.CFG.d["data_dir"] = self.old_dir

    def add(self, folder, uid, msgid, irt, subject, ts, atts="", body=""):
        self.c.execute("insert into msgs(folder,uidv,uid,msgid,irt,refs,ts,frm,to_,cc,subject,atts,body,seen,"
                       "flagged,answered,has_body) values(?,1,?,?,?,?,?,?,'me@example.com','',?,?,?,1,0,0,?)",
                       (folder, uid, msgid, irt, irt, 1700000000 + ts, "Linh <linh@cust.vn>", subject, atts,
                        body, int(bool(body))))

    def run_cmd(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            a = glintmail.parser().parse_args(list(argv) + ["--no-sync"])
            a.fn(a)
        return out.getvalue()

    def full(self, *argv):
        return json.loads(self.run_cmd("thread", "inbox:3", "--full", "--json", *argv))

    def fetched(self):
        return [c[2] for c in self.server.calls if c[:2] == ("uid", "FETCH")]

    def test_every_mail_oldest_first_with_its_whole_text(self):
        got = self.full()
        self.assertEqual([d["id"] for d in got], ["inbox:1", "sent:2", "inbox:3"])     # not the other mail
        self.assertIn("Dear Eric, please see the portal.", got[0]["text"])
        self.assertIn("OLTC", got[0]["text"])
        self.assertIn("old text", got[1]["text"])                     # the whole text, quote included
        self.assertTrue(got[2]["text"].startswith("Thanks, see you."))
        self.assertEqual(got[0]["attachments"], [{"name": "po.pdf", "kb": 2, "inline": False}])
        self.assertEqual(got[0]["message_id"], "<t1@x>")
        self.assertEqual(got[0]["cc"], "")                            # the index's own fields stay
        self.assertFalse(any(d["truncated"] for d in got))
        self.assertFalse(any("snippet" in d or "note" in d for d in got))

    def test_cache_first_then_one_connection_for_the_rest(self):
        self.full()
        self.assertEqual(self.connections, 1)
        self.assertEqual(self.fetched(), ["3"])                       # the two cached mails are not asked for
        self.assertEqual(glintmail.cache_get(glintmail.cache_path("INBOX", 1, 3)), THIRD)    # kept for next time
        self.full()
        self.assertEqual(self.connections, 1)                         # all in the cache now: no server

    def test_many_missing_mails_share_one_connection(self):
        for path in (glintmail.cache_path("INBOX", 1, 1), glintmail.cache_path(SENT, 1, 2)):
            os.remove(path)
        self.server.mails.update({("INBOX", 1): FIRST, (SENT, 2): SECOND})
        got = self.full()
        self.assertEqual(self.connections, 1)
        self.assertEqual(sorted(self.fetched()), ["1", "2", "3"])
        self.assertIn("old text", got[1]["text"])

    def test_new_text_only(self):
        got = self.full("--new")
        self.assertEqual([d["text"] for d in got[1:]], ["Noted.", "Thanks, see you."])

    def test_max_chars_cuts_and_says_so(self):
        got = self.full("--new", "--max-chars", "6")
        self.assertEqual(got[2]["text"], "Thanks")
        self.assertTrue(got[2]["truncated"])
        self.assertEqual(got[2]["chars"], len("Thanks, see you."))
        self.assertEqual(got[1]["text"], "Noted.")                    # exactly 6: not cut
        self.assertFalse(got[1]["truncated"])
        out = self.run_cmd("thread", "inbox:3", "--full", "--new", "--max-chars", "6")
        self.assertIn("Thanks\n[… cut at 6 of 16 characters]", out)
        with self.assertRaises(SystemExit):
            self.run_cmd("thread", "inbox:3", "--full", "--max-chars", "0")

    def test_markdown(self):
        got = self.full("--markdown")
        md = got[0]["text"]
        self.assertIn("## Order 12", md)
        self.assertIn("Dear **Eric**, please see [the portal](https://portal.example.com/po?id=12).", md)
        self.assertIn("| Item | Qty |\n| --- | --- |\n| OLTC | 2 |", md)
        self.assertNotIn("color:red", md)
        self.assertNotIn("x()", md)
        self.assertEqual(self.full("--markdown", "--new")[1]["text"], "Noted.")     # a plain-text mail stays text

    def test_text_output(self):
        out = self.run_cmd("thread", "inbox:3", "--full", "--new")
        self.assertIn("── inbox:1  ", out)
        self.assertIn("   To:     me@example.com", out)
        self.assertIn("   Attach: po.pdf (2 KB)", out)
        self.assertLess(out.find("Dear Eric"), out.find("── sent:2"))
        self.assertIn("\nNoted.\n", out)

    def test_server_out_of_reach_falls_back_to_the_index(self):
        def offline(*a, **kw):
            raise OSError("network is unreachable")
        glintmail.imap = offline
        got = self.full()
        self.assertEqual(got[2]["text"], "Thanks, see you. (indexed)")
        self.assertIn("could not be reached", got[2]["note"])
        self.assertIn("Dear Eric", got[0]["text"])                    # the cached ones are whole

    def test_mail_gone_from_the_server(self):
        self.server.mails.clear()
        got = self.full()
        self.assertIn("no mail inbox:3", got[2]["note"])
        self.assertEqual(self.connections, 1)

    def test_light_copy_of_a_big_mail_is_used(self):
        light = FIRST.replace(b"QUFB" * 700, b"").replace(
            b'filename="po.pdf"\r\n', b'filename="po.pdf"\r\nX-Glintmail-Part: 2\r\nX-Glintmail-Size: 5000000\r\n')
        os.remove(glintmail.cache_path("INBOX", 1, 1))
        glintmail.cache_put(glintmail.light_path("INBOX", 1, 1), light)
        glintmail.cache_put(glintmail.cache_path("INBOX", 1, 3), THIRD)
        got = self.full()
        self.assertEqual(self.connections, 0)
        self.assertEqual(got[0]["attachments"][0]["kb"], 5000000 // 1024)

    def test_plain_thread_is_unchanged(self):
        def no_server(*a, **kw):
            raise AssertionError("plain thread must not connect")
        glintmail.imap = no_server
        got = json.loads(self.run_cmd("thread", "inbox:3", "--json"))
        rows = glintmail.thread_rows(self.c, self.c.execute("select * from msgs where uid=3").fetchone())
        self.assertEqual(got, [glintmail.row_out(r) for r in rows])
        self.assertEqual(got[0]["attachments"], ["po.pdf"])
        out = self.run_cmd("thread", "inbox:3")
        self.assertIn("   [po.pdf]\n   Order 12 Dear Eric\n", out)
        self.assertNotIn("Attach:", out)

    def test_full_only_flags_need_full(self):
        for flag in (["--new"], ["--markdown"], ["--max-chars", "10"]):
            with self.assertRaises(SystemExit) as e:
                self.run_cmd("thread", "inbox:3", *flag)
            self.assertIn("--full", str(e.exception))


class ReadMarkdown(unittest.TestCase):
    def setUp(self):
        self.old_dir = glintmail.CFG.d["data_dir"]
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        c = glintmail.db()
        c.execute("insert into msgs(folder,uidv,uid,msgid,subject) values('INBOX',1,1,'<t1@x>','Order 12')")
        c.commit()
        c.close()
        glintmail.cache_put(glintmail.cache_path("INBOX", 1, 1), FIRST)

    def tearDown(self):
        shutil.rmtree(glintmail.CFG.d["data_dir"], ignore_errors=True)
        glintmail.CFG.d["data_dir"] = self.old_dir

    def read(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            a = glintmail.parser().parse_args(["read", "inbox:1"] + list(argv))
            a.fn(a)
        return out.getvalue()

    def test_read_markdown(self):
        d = json.loads(self.read("--markdown", "--json"))
        self.assertIn("[the portal](https://portal.example.com/po?id=12)", d["text"])
        self.assertIn("| Item | Qty |", d["text"])
        self.assertEqual(d["attachments"], [{"name": "po.pdf", "kb": 2, "inline": False}])
        out = self.read("--markdown")
        self.assertIn("Attach:  po.pdf (2 KB)", out)
        self.assertIn("## Order 12", out)

    def test_read_without_markdown_is_unchanged(self):
        d = json.loads(self.read("--json"))
        self.assertEqual(d["text"], glintmail.html_to_text(ORDER_HTML))
        self.assertNotIn("|", d["text"])
        self.assertEqual(list(d), ["id", "date", "from", "to", "cc", "subject", "message_id", "attachments",
                                   "big_attachments", "text"])


class HtmlToMarkdown(unittest.TestCase):
    md = staticmethod(glintmail.html_to_markdown)

    def test_headings_emphasis_links(self):
        self.assertEqual(self.md("<h1>Title</h1><p><strong>bold</strong> and <em>soft</em> <i> </i>x</p>"),
                         "# Title\n\n**bold** and *soft* x")
        self.assertEqual(self.md('<a href="https://a.example/x y">site</a> <a href="mailto:j@x.com">j@x.com</a> '
                                 '<a href="cid:logo">logo</a> <a href="https://b.example"><img src="b.png"></a>'),
                         "[site](https://a.example/x%20y) j@x.com logo")
        self.assertEqual(self.md('<a href="https://a.example">https://a.example</a>'), "https://a.example")

    def test_lists(self):
        self.assertEqual(self.md("<p>Steps:</p><ol><li>one</li><li>two<ul><li>a</li></ul></li></ol><p>end</p>"),
                         "Steps:\n\n1. one\n2. two\n  - a\n\nend")

    def test_tables(self):
        h = ("<table><thead><tr><th>Model</th><th>Price | USD</th></tr></thead>"
             "<tr><td><p>M III</p><p>500</p></td><td>1,200</td></tr><tr><td colspan=2>Total</td></tr></table>")
        self.assertEqual(self.md(h), "| Model | Price \\| USD |\n| --- | --- |\n| M III<br>500 | 1,200 |\n| Total | |")
        # a table for layout: one column, or tables inside it, gives its cells as text
        self.assertEqual(self.md("<table><tr><td>Hello</td></tr><tr><td>World</td></tr></table>"), "Hello\n\nWorld")
        nested = ("<table><tr><td><table><tr><td>a</td><td>b</td></tr><tr><td>1</td><td>2</td></tr></table>"
                  "</td></tr></table>")
        self.assertEqual(self.md(nested), "| a | b |\n| --- | --- |\n| 1 | 2 |")

    def test_scripts_styles_and_blank_lines(self):
        self.assertEqual(self.md("<style>.x{}</style><script>bad()</script><!-- c --><p>a</p>"
                                 "<p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>b</p>"), "a\n\nb")

    def test_quote_and_pre(self):
        self.assertEqual(self.md("<blockquote>one<br>two</blockquote><pre>  x = 1\n  y</pre>"),
                         "> one\n> two\n\n```\n  x = 1\n  y\n```")

    def test_broken_html_does_not_crash(self):
        for h in ("<<<>>", "<b><i>x</b></i>", "<td>a<tr><td>b", "<table><tr><td>a<td>b<tr><td>1<td>2",
                  "<a href='https://x.example'>open", "</table></td></a>", "", None, "<" * 5000):
            self.assertIsInstance(self.md(h), str)
        self.assertEqual(self.md("<table><tr><td>a<td>b<tr><td>1<td>2"), "| a | b |\n| --- | --- |\n| 1 | 2 |")
        with unittest.mock.patch.object(glintmail, "_markdown", side_effect=ValueError("odd")):
            self.assertEqual(self.md("<div>a</div><div>b</div>"), "a\nb")     # html_to_text instead

    def test_new_text_finds_a_bold_quote_header(self):
        md = self.md("<div>Noted.</div><div><b>From:</b> Jane &lt;jane@x.com&gt;<br><b>Sent:</b> Monday<br>"
                     "<b>To:</b> me<br><b>Subject:</b> PO</div><div>old</div>")
        self.assertIn("**From:** Jane", md)
        self.assertEqual(glintmail.md_new_text(md), "Noted.")
        self.assertEqual(glintmail.md_new_text("> just a quote"), "> just a quote")


if __name__ == "__main__":
    unittest.main()
