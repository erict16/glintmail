"""#139: search finds people and files too (All / Mail / People / Files), the atts table and its backfill,
type: and filename:, `glintmail people` and `glintmail files`. Offline: a fake server and the demo mailbox."""
import contextlib, io, json, os, shutil, sqlite3, sys, tempfile, time, unittest
from email.message import EmailMessage

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail as R  # noqa: E402
import glintmail_app as A  # noqa: E402

# Outlook's signature logo (inline, with a Content-ID), a PDF in RFC 2231 Chinese, a drawing, an
# Exmail inline picture, an attached mail without a name
STRUCTURE = (b'(((("TEXT" "PLAIN" ("CHARSET" "utf-8") NIL NIL "7BIT" 20 1 NIL NIL NIL)'
             b'("TEXT" "HTML" ("CHARSET" "utf-8") NIL NIL "7BIT" 90 2 NIL NIL NIL) "ALTERNATIVE" ("BOUNDARY" "a") NIL NIL)'
             b'("IMAGE" "PNG" ("NAME" "image001.png") "<image001.png@01DB>" NIL "BASE64" 4000 NIL ("INLINE" ("FILENAME" "image001.png")) NIL) '
             b'"RELATED" ("BOUNDARY" "r") NIL NIL)'
             b'("APPLICATION" "PDF" NIL NIL NIL "BASE64" 40000 NIL ("ATTACHMENT" ("FILENAME*" "utf-8\'\'%E6%8A%A5%E4%BB%B7%E5%8D%95.pdf")) NIL) '
             b'("APPLICATION" "OCTET-STREAM" ("NAME" "CV2III-600D_2D.dwg") NIL NIL "BASE64" 800 NIL ("ATTACHMENT" ("FILENAME" "CV2III-600D_2D.dwg")) NIL) '
             b'("IMAGE" "JPEG" ("NAME" "1A2B3C4D@5E6F.jpg") "<1A2B3C4D@5E6F>" NIL "BASE64" 800 NIL NIL NIL) '
             b'"MIXED" ("BOUNDARY" "m") NIL NIL)')
HEADER = (b"From: Hoa Nguyen <hoa.nguyen@partner.vn>\r\nTo: Me <me@example.com>, =?utf-8?b?5byg5Lyf?= <zhang.wei@acme.cn>\r\n"
          b"Subject: HLG_Inquiry OLTC CV2III-600D\r\nMessage-ID: <h1@x>\r\nDate: Thu, 26 Nov 2026 10:00:00 +0800\r\n\r\n")


def quiet(fn, *a):
    with contextlib.redirect_stderr(io.StringIO()):
        return fn(*a)


class Server:
    """Answers SEARCH and FETCH for one folder of mails {uid: (header, structure)}, the way imaplib hands it over."""
    def __init__(self, mails, uidv=1):
        self.mails, self.uidv, self.calls = mails, uidv, []

    def select(self, name, readonly=True):
        self.calls.append(("select", name))
        return ("OK", [b"1"]) if name.strip('"') in ("INBOX", "Sent Messages", "Junk") else ("NO", [b"no such folder"])

    def response(self, code):
        return code, [str(self.uidv).encode()]

    def noop(self):
        return "OK", [b""]

    def uid(self, cmd, *args):
        self.calls.append((cmd,) + args)
        if cmd == "SEARCH":
            return "OK", [" ".join(map(str, sorted(self.mails))).encode()]
        if cmd != "FETCH":
            return "OK", [b""]
        out = []
        for k, u in enumerate(int(x) for x in args[0].split(",")):
            if u not in self.mails:
                continue
            hdr, bs = self.mails[u]
            if "BODY.PEEK[HEADER]" in args[1]:
                out += [(b'%d (UID %d FLAGS (\\Seen) INTERNALDATE "26-Nov-2026 02:00:00 +0000" RFC822.SIZE 9000 '
                         b'BODYSTRUCTURE %s BODY[HEADER] {%d}' % (k + 1, u, bs, len(hdr)), hdr), b")"]
            elif "BODYSTRUCTURE" in args[1]:
                out.append(b"%d (UID %d BODYSTRUCTURE %s)" % (k + 1, u, bs))
        return "OK", out


class Index(unittest.TestCase):
    def setUp(self):
        self.cfg = R.CFG
        R.CFG = R.Cfg(dict(R.DEFAULTS, user="me@example.com", data_dir=tempfile.mkdtemp()))
        self.addCleanup(shutil.rmtree, R.CFG.home, True)
        self.addCleanup(setattr, R, "CFG", self.cfg)
        self.c = R.db()
        self.addCleanup(self.c.close)

    def files(self, uid=7):
        return [dict(r) for r in self.c.execute(
            "select a.part, a.n, a.name, a.kind, a.size, a.inline from atts a join msgs m on m.id=a.msg_id "
            "where m.uid=? order by a.rowid", (uid,))]

    def test_structure_gives_one_row_per_file(self):
        items = R.fetch_items([b"1 (UID 7 BODYSTRUCTURE " + STRUCTURE + b")"], 7)
        got = R.bs_files(items[b"BODYSTRUCTURE"])
        self.assertEqual([(f["part"], f["name"], f["inline"]) for f in got], [
            ("1.2", "image001.png", True), ("2", "报价单.pdf", False), ("3", "CV2III-600D_2D.dwg", False),
            ("4", "1A2B3C4D@5E6F.jpg", True)])
        self.assertEqual(got[1]["size"], 30000)                 # base64: the size once decoded
        self.assertEqual(R.file_kind("x.DWG"), "drawing")
        self.assertEqual(R.file_kind("scan", "application/pdf"), "pdf")

    def test_attached_mail_and_a_mail_that_is_one_file(self):
        bs = R.fetch_items([b'1 (UID 1 BODYSTRUCTURE (("TEXT" "PLAIN" NIL NIL NIL "7BIT" 5 1 NIL NIL NIL) '
                            b'("MESSAGE" "RFC822" NIL NIL NIL "7BIT" 300 ("Mon, 1 Jan 2026" "Old quote" NIL NIL NIL NIL NIL NIL NIL NIL) '
                            b'("TEXT" "PLAIN" NIL NIL NIL "7BIT" 5 1 NIL NIL NIL) 10 NIL NIL NIL) "MIXED" ("BOUNDARY" "b") NIL NIL))'], 1)
        self.assertEqual([(f["part"], f["name"]) for f in R.bs_files(bs[b"BODYSTRUCTURE"])], [("2", "Old quote.eml")])
        scan = R.fetch_items([b'1 (UID 1 BODYSTRUCTURE ("APPLICATION" "PDF" ("NAME" "scan.pdf") NIL NIL "BASE64" 400 NIL NIL NIL))'], 1)
        self.assertEqual([(f["part"], f["name"]) for f in R.bs_files(scan[b"BODYSTRUCTURE"])], [("1", "scan.pdf")])
        text = R.fetch_items([b'1 (UID 1 BODYSTRUCTURE ("TEXT" "PLAIN" ("CHARSET" "utf-8") NIL NIL "7BIT" 4 1 NIL NIL NIL))'], 1)
        self.assertEqual(R.bs_files(text[b"BODYSTRUCTURE"]), [])

    def test_sync_fills_files_and_people(self):
        quiet(R.sync_headers, Server({7: (HEADER, STRUCTURE)}), self.c, "INBOX")
        self.assertEqual([(f["name"], f["n"], f["inline"]) for f in self.files()], [
            ("image001.png", -1, 1), ("报价单.pdf", 0, 0), ("CV2III-600D_2D.dwg", 1, 0), ("1A2B3C4D@5E6F.jpg", -1, 1)])
        people = dict(self.c.execute("select addr, name from people").fetchall())
        self.assertEqual(people, {"hoa.nguyen@partner.vn": "Hoa Nguyen", "me@example.com": "Me", "zhang.wei@acme.cn": "张伟"})
        self.assertEqual(self.c.execute("select att_rows from msgs").fetchone()[0], 1)
        # a mail gone from the index takes its files and people with it
        self.c.execute("delete from msgs")
        self.assertEqual(self.c.execute("select count(*) from atts").fetchone()[0], 0)
        self.assertEqual(self.c.execute("select count(*) from pmsg").fetchone()[0], 0)

    def test_the_text_decides_which_pictures_are_files(self):
        # Foxmail marks a picture the text shows as an attachment: once the text is in, it is not a file
        bs = (b'(("TEXT" "HTML" ("CHARSET" "utf-8") NIL NIL "7BIT" 60 2 NIL NIL NIL) '
              b'("IMAGE" "PNG" ("NAME" "logo.png") "<logo@x>" NIL "BASE64" 300 NIL ("ATTACHMENT" ("FILENAME" "logo.png")) NIL) '
              b'("IMAGE" "PNG" ("NAME" "photo.png") "<photo@x>" NIL "BASE64" 300 NIL ("ATTACHMENT" ("FILENAME" "photo.png")) NIL) '
              b'"MIXED" ("BOUNDARY" "B") NIL NIL)')
        quiet(R.sync_headers, Server({7: (HEADER, bs)}), self.c, "INBOX")
        self.assertEqual([(f["name"], f["n"]) for f in self.files()], [("logo.png", 0), ("photo.png", 1)])
        raw = (b"Content-Type: multipart/mixed; boundary=B\r\n\r\n--B\r\nContent-Type: text/html\r\n\r\n"
               b'<p>Hi</p><img src="cid:logo@x">\r\n--B--\r\n')
        R.store_bodies(self.c, "INBOX", {7: raw})
        self.assertEqual([(f["name"], f["n"], f["inline"]) for f in self.files()], [("logo.png", -1, 1), ("photo.png", 0, 0)])

    def old_index(self):
        """An index made by index version 2: no att_rows, no atts or people rows."""
        quiet(R.sync_headers, Server({7: (HEADER, STRUCTURE), 8: (HEADER.replace(b"<h1@x>", b"<h2@x>"), b'("TEXT" "PLAIN" NIL NIL NIL "7BIT" 4 1 NIL NIL NIL)')}),
                       self.c, "INBOX")
        self.c.close()
        c = sqlite3.connect(os.path.join(R.CFG.home, "index.db"))
        c.executescript("delete from atts; delete from people; delete from pmsg; drop index msgs_att_rows; "
                        "alter table msgs drop column att_rows; update meta set v='2' where k='schema';")
        c.commit()
        c.close()
        self.c = R.db()
        self.addCleanup(self.c.close)

    def test_backfill(self):
        self.old_index()
        self.assertEqual(self.c.execute("select v from meta where k='schema'").fetchone()[0], str(R.SCHEMA_VERSION))
        # people come from the index itself; files wait for the server, only for mail that has some
        self.assertEqual(self.c.execute("select count(distinct msg_id) from pmsg").fetchone()[0], 2)
        self.assertEqual([r[0] for r in self.c.execute("select uid from msgs where att_rows=0")], [7])
        srv = Server({7: (HEADER, STRUCTURE)})
        todo = R.atts_todo(self.c)
        self.assertEqual(list(todo), ["INBOX"])
        self.assertEqual(R.fill_atts_on(srv, self.c, "INBOX", todo["INBOX"]), 1)
        self.assertEqual([c for c in srv.calls if c[0] == "FETCH"], [("FETCH", "7", "(UID BODYSTRUCTURE)")])
        self.assertEqual(len(self.files()), 4)
        self.assertEqual(R.atts_todo(self.c), {})               # done once: nothing asked again

    def test_backfill_lets_gone_mail_and_folders_be(self):
        self.old_index()
        self.c.execute("update msgs set att_rows=0")
        self.c.execute("update msgs set folder='Gone' where uid=8")
        self.c.commit()
        srv = Server({})                                        # the server no longer has uid 7
        for f, rows in R.atts_todo(self.c).items():
            R.fill_atts_on(srv, self.c, f, rows)
        self.assertEqual(R.atts_todo(self.c), {})
        self.assertEqual(self.c.execute("select count(*) from atts").fetchone()[0], 0)

    def test_backfill_with_a_new_uidvalidity_reads_nothing_wrong(self):
        self.old_index()
        srv = Server({7: (HEADER, STRUCTURE)}, uidv=99)
        for f, rows in R.atts_todo(self.c).items():
            R.fill_atts_on(srv, self.c, f, rows)
        self.assertEqual(self.files(), [])
        self.assertFalse([c for c in srv.calls if c[0] == "FETCH"])


def mail(frm, to, subject, files=(), cc=(), logo=False):
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = A.formataddr(frm), ", ".join(A.formataddr(x) for x in to), subject
    if cc:
        msg["Cc"] = ", ".join(A.formataddr(x) for x in cc)
    msg["Message-ID"] = A.make_msgid(domain="example.org")
    msg.set_content("Hello")
    if logo:
        msg.add_alternative('<p>Hello</p><img src="cid:logo@x">', subtype="html")
        msg.get_body(("html",)).add_related(b"\x89PNG\r\n\x1a\nlogo", "image", "png", cid="<logo@x>", filename="image001.png")
    for name in files:
        msg.add_attachment(b"%PDF-1.4 " + name.encode(), "application", "octet-stream", filename=name)
    return msg.as_bytes(policy=R.OUT_POLICY)


ME = ("You", "you@example.com")
HOA = ("Hoa Nguyen", "hoa.nguyen@partner.vn")
ZW = ("张伟", "zhang.wei@acme.cn")
SPAM = ("Win Big", "winner@spam.example")


class Searches(unittest.TestCase):
    """api_search_people / api_search_files (the app) and `glintmail people` / `glintmail files` (the agent)."""

    @classmethod
    def setUpClass(cls):
        cls.cfg = R.CFG
        cls.b = A.Backend(demo=True, demo_lang="en")
        cls.b.exec("delete from msgs")
        cls.b.exec("delete from fts")
        cls.b.demo_raw.clear()
        f = R.CFG.folders
        now = int(time.time()) - 5 * 86400
        for k, (folder, raw) in enumerate((
                ("inbox", mail(HOA, [ME], "Drawing CV2III-600D", ["CV2III-600D_2D.dwg", "CV2III-600D_3D.pdf"], logo=True)),
                ("inbox", mail(HOA, [ME], "Old quotation", ["Quotation_HN-77.pdf"])),
                ("inbox", mail(ZW, [ME], "报价", ["报价单.xlsx"], logo=True)),
                ("sent", mail(ME, [ZW], "Re: 报价", ["PO-1234.pdf"], cc=[HOA])),
                ("inbox", mail(("GitHub", "noreply@github.com"), [ME], "Notice", ["report.pdf"])),
                ("junk", mail(SPAM, [ME], "You won", ["prize.pdf", "setup.exe"])),
        )):
            cls.b.demo_insert(f[folder], raw, now - k * 86400, 1, 0)

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        R.CFG = cls.cfg

    def people(self, q):
        return [p["addr"] for p in self.b.api_search_people({"q": q})["rows"]]

    def files(self, q, **kw):
        return [x["name"] for x in self.b.api_search_files(dict(q=q, **kw))["rows"]]

    def test_people(self):
        self.assertEqual(self.people("hoa"), ["hoa.nguyen@partner.vn"])
        self.assertEqual(self.people("张伟"), ["zhang.wei@acme.cn"])          # two Chinese letters
        self.assertEqual(self.people("Nguyen"), ["hoa.nguyen@partner.vn"])
        self.assertEqual(self.people("you"), [])                             # never yourself
        self.assertEqual(self.people("github"), [])                          # nor a no-reply sender
        self.assertEqual(self.people("winner"), [])                          # junk only with in:junk
        self.assertEqual(self.people("winner in:junk"), ["winner@spam.example"])
        hoa = self.b.api_search_people({"q": "hoa"})["rows"][0]
        self.assertEqual((hoa["name"], hoa["mails"], hoa["sent"]), ("Hoa Nguyen", 3, 1))
        # you wrote to both: the one with more words matched first, then the latest
        self.assertEqual(self.people("hoa acme"), ["hoa.nguyen@partner.vn", "zhang.wei@acme.cn"])
        self.assertEqual(self.people("from:zhang"), ["zhang.wei@acme.cn"])
        self.assertEqual(self.people("to:hoa"), ["hoa.nguyen@partner.vn"])  # cc'd on mail you sent
        self.assertEqual(self.people("from:nobody"), [])

    def test_files(self):
        self.assertEqual(self.files("600D"), ["CV2III-600D_2D.dwg", "CV2III-600D_3D.pdf"])
        self.assertNotIn("image001.png", self.files("png"))                 # signature logos are not files
        self.assertEqual(self.files("quotation"), ["Quotation_HN-77.pdf"])
        self.assertEqual(self.files("pdf"), ["CV2III-600D_3D.pdf", "Quotation_HN-77.pdf", "PO-1234.pdf", "report.pdf"])
        self.assertEqual(self.files("from:hoa pdf"), ["CV2III-600D_3D.pdf", "Quotation_HN-77.pdf"])
        self.assertEqual(self.files("hoa drawing"), ["CV2III-600D_2D.dwg"])  # her name, a kind of file
        self.assertEqual(self.files("type:drawing"), ["CV2III-600D_2D.dwg"])
        self.assertEqual(self.files("type:sheet"), ["报价单.xlsx"])
        self.assertEqual(self.files("type:xlsx"), ["报价单.xlsx"])
        self.assertEqual(self.files("filename:600D type:pdf"), ["CV2III-600D_3D.pdf"])
        self.assertEqual(self.files("pdf to:zhang"), ["PO-1234.pdf"])
        self.assertEqual(self.files("pdf in:sent"), ["PO-1234.pdf"])
        self.assertEqual(self.files("pdf -quotation -report -PO"), ["CV2III-600D_3D.pdf"])
        self.assertNotIn("prize.pdf", self.files("prize"))                   # junk left out
        self.assertEqual(self.files("in:junk"), ["prize.pdf", "setup.exe"])
        old = self.b.api_search_files({"q": "type:pdf"})["rows"]
        day = time.strftime("%Y-%m-%d", time.localtime(old[1]["ts"]))
        self.assertEqual(self.files("pdf before:" + day), ["PO-1234.pdf", "report.pdf"])
        self.assertEqual(self.files("pdf since:" + day)[:2], ["CV2III-600D_3D.pdf", "Quotation_HN-77.pdf"])
        self.assertEqual(self.files("", who="zhang.wei@acme.cn"), ["报价单.xlsx", "PO-1234.pdf"])
        self.assertEqual(self.b.api_search_files({"q": ""}), {"rows": [], "more": False})
        r = self.b.api_search_files({"q": "in:junk exe"})["rows"][0]
        self.assertTrue(r["program"])
        page = self.b.api_search_files({"q": "pdf", "limit": 3})
        self.assertTrue(page["more"])
        self.assertEqual(len(self.b.api_search_files({"q": "pdf", "limit": 3, "offset": 3})["rows"]), 1)

    def test_a_file_row_opens_its_own_file(self):
        for r in self.b.api_search_files({"q": "in:junk"})["rows"] + self.b.api_search_files({"q": "type:pdf"})["rows"]:
            parts, light = self.b.files_of(r["id"])
            self.assertEqual(R.fname(parts[r["i"]]), r["name"])
        r = self.b.api_search_files({"q": "exe in:junk"})["rows"][0]
        self.assertTrue(self.b.api_attachment({"id": r["id"], "i": r["i"], "name": r["name"], "action": "open"})["program"])

    def test_mail_search_operators(self):
        subj = lambda q, **kw: sorted(x["subject"] for x in self.b.api_search(dict(q=q, **kw))["rows"])   # noqa: E731
        self.assertEqual(subj("type:drawing"), ["Drawing CV2III-600D"])
        self.assertEqual(subj("type:pdf from:hoa"), ["Drawing CV2III-600D", "Old quotation"])
        self.assertEqual(subj("filename:HN-77"), ["Old quotation"])
        self.assertEqual(subj("", who="zhang.wei@acme.cn"), ["Re: 报价", "报价"])
        self.assertEqual(subj("type:image"), [])                             # a logo is no picture file

    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            a = R.parser().parse_args(list(argv))
            a.fn(a)
        return out.getvalue()

    def test_cli_gives_what_the_app_gives(self):
        for q in (["hoa"], ["张伟"], ["from:zhang"], ["winner", "in:junk"]):
            got = json.loads(self.run_cli("people", *q, "--json", "--no-sync"))
            app = self.b.api_search_people({"q": " ".join(q)})["rows"]
            self.assertEqual([(p["addr"], p["mails"]) for p in got], [(p["addr"], p["mails"]) for p in app], q)
        for q in (["pdf"], ["from:hoa", "pdf"], ["type:drawing"], ["600D"]):
            got = json.loads(self.run_cli("files", *q, "--json", "--no-sync"))
            app = self.b.api_search_files({"q": " ".join(q)})["rows"]
            self.assertEqual([(x["id"], x["i"], x["name"]) for x in got], [(x["id"], x["i"], x["name"]) for x in app], q)
        self.assertEqual([x["name"] for x in json.loads(self.run_cli("files", "--from", "hoa", "--type", "pdf", "--json", "--no-sync"))],
                         ["CV2III-600D_3D.pdf", "Quotation_HN-77.pdf"])
        self.assertIn("Hoa Nguyen", self.run_cli("people", "hoa", "--no-sync"))
        with self.assertRaises(SystemExit):
            self.run_cli("files", "--no-sync")

    def test_cli_saves_the_files(self):
        out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, out, True)
        for (folder, uid), raw in self.b.demo_raw.items():         # kept on disk: nothing is asked of the server
            R.cache_put(R.cache_path(folder, 1, uid), raw)
        got = json.loads(self.run_cli("files", "600D", "--save", out, "--json", "--no-sync"))
        self.assertEqual(sorted(os.listdir(out)), ["CV2III-600D_2D.dwg", "CV2III-600D_3D.pdf"])
        with open(os.path.join(out, "CV2III-600D_3D.pdf"), "rb") as f:
            self.assertEqual(f.read(), b"%PDF-1.4 CV2III-600D_3D.pdf")
        self.assertTrue(all(x["saved"] for x in got))


if __name__ == "__main__":
    unittest.main()
