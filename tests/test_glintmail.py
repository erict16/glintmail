"""Offline tests: python -m unittest discover -s tests"""
import base64, contextlib, email, io, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, time, unittest
from email import policy
from email.message import EmailMessage
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail  # noqa: E402

glintmail.CFG = glintmail.Cfg(dict(glintmail.DEFAULTS, user="me@example.com", name="Me", utc_offset_hours=8, lang="zh",
                           signature_marks=["+1 555 0100"], require_cc=["boss@example.com"]))
SIG = "<div>Me</div><div>M: +1 555 0100</div>"

ORIG = (b"From: \"Linh\" <linh@cust.vn>\r\nTo: me@example.com, hoa@partner.vn\r\nCc: boss@example.com\r\n"
        b"Subject: =?utf-8?b?5Zue5aSN77yaIFBPLTEyMzQ=?=\r\nDate: Mon, 16 Nov 2026 08:10:47 +0800\r\n"
        b"Message-ID: <abc@cust.vn>\r\nReferences: <root@cust.vn>\r\nMIME-Version: 1.0\r\n"
        b"Content-Type: multipart/related; boundary=\"B\"\r\n\r\n--B\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
        b"<p>Please send the drawing.</p><img src=\"cid:logo1\">\r\n--B\r\nContent-Type: image/png\r\n"
        b"Content-ID: <logo1>\r\nContent-Transfer-Encoding: base64\r\n\r\niVBORw0KGgo=\r\n--B--\r\n")


def orig():
    return email.message_from_bytes(ORIG, policy=policy.default)


class Basics(unittest.TestCase):
    def test_mutf7_roundtrip(self):
        for s in ("INBOX", "Sent Messages", "其他文件夹", "A&B"):
            self.assertEqual(glintmail.mutf7_decode(glintmail.mutf7(s)), s)
        self.assertEqual(glintmail.mutf7("A&B"), "A&-B")

    def test_bodystructure_names(self):
        blob = (b'("APPLICATION" "OCTET-STREAM" ("NAME" "=?utf-8?b?5LiK5rW3LmR3Zw==?=") NIL NIL "BASE64" 10) '
                b'("IMAGE" "PNG" ("NAME" "61C78120@0F57F725.A1C871690000") NIL) '
                b'("IMAGE" "PNG" ("NAME" "A71D6834@7680436B.0A0FF86A00000000.png") NIL) '
                b'("APPLICATION" "PDF" ("NAME" {9}\r\nplain.pdf) NIL)')
        self.assertEqual(glintmail.bs_names(blob), ["上海.dwg", "plain.pdf"])

    def test_new_text_and_bare_subject(self):
        self.assertEqual(glintmail.new_text("Noted.\n\n发件人: a\n发送时间: 2026年11月1日\n主题: x\nold"), "Noted.")
        self.assertEqual(glintmail.bare_subject("回复： Re: Fw: Order 12"), "order 12")

    def test_big_attachment_lines_hide_links(self):
        t = "从腾讯企业邮箱发来的超大附件\nmodel.stp (52.3M, 2026年11月30日 到期)\nhttps://mail.example.com/download?x"
        lines = glintmail.big_attachment_lines(t)
        self.assertTrue(any("model.stp" in x for x in lines))
        self.assertFalse(any("http" in x for x in lines))

    def test_subjects(self):
        self.assertEqual(glintmail.reply_subject("Order"), "Re: Order")
        self.assertEqual(glintmail.reply_subject("回复： Order"), "回复： Order")     # its own reply prefix
        self.assertEqual(glintmail.reply_subject("RE: Order"), "RE: Order")
        self.assertEqual(glintmail.forward_subject("Re: Order"), "Fw: Re: Order")


class Recipients(unittest.TestCase):
    def test_reply_all_drops_self_and_keeps_cc(self):
        to, cc = glintmail.reply_recipients(orig(), True, "me@example.com")
        self.assertEqual([a for _, a in to], ["linh@cust.vn", "hoa@partner.vn"])
        self.assertEqual([a for _, a in cc], ["boss@example.com"])

    def test_reply_to_own_mail_goes_to_its_recipients(self):
        m = email.message_from_bytes(ORIG.replace(b'From: "Linh" <linh@cust.vn>', b"From: me@example.com"),
                                     policy=policy.default)
        to, cc = glintmail.reply_recipients(m, True, "me@example.com", remove=["hoa@partner.vn"])
        self.assertEqual([a for _, a in to], [])
        self.assertEqual([a for _, a in cc], ["boss@example.com"])

    def test_extra_and_duplicates(self):
        to, cc = glintmail.reply_recipients(orig(), False, "me@example.com", extra_cc=["Boss@example.com", "x@y.z"])
        self.assertEqual([a for _, a in to], ["linh@cust.vn"])
        self.assertEqual([a for _, a in cc], ["boss@example.com", "x@y.z"])


class Drafts(unittest.TestCase):
    def build(self, body="<div>Dear Linh,</div><div>Noted, thank you.</div>", **kw):
        o = orig()
        to, cc = glintmail.reply_recipients(o, True, "me@example.com")
        msg = glintmail.build_message(body, to, cc, glintmail.reply_subject(glintmail.hdr(o, "Subject")), o, "reply",
                                  signature_html=SIG, **kw)
        return email.message_from_bytes(msg.as_bytes(policy=glintmail.OUT_POLICY), policy=policy.default)

    def test_reply_has_signature_quote_image_and_headers(self):
        m = self.build()
        self.assertEqual(m["In-Reply-To"], "<abc@cust.vn>")
        self.assertIn("<root@cust.vn>", m["References"])
        self.assertEqual(str(m["Subject"]), "回复： PO-1234")      # its own reply prefix is not doubled
        html = m.get_body(("html",)).get_content()
        self.assertLess(html.find("+1 555 0100"), html.find("发件人"))
        self.assertIn("cid:logo1", html)
        self.assertEqual(glintmail.check_message(m, reply=True), [])

    def test_long_message_ids_stay_raw(self):
        long_id = "<d0425af1094366e3ae8f29d3fde9e1d11ec2bdcf.b4c078c5aa1b2c3d4e5f60718293a4b5c6d7e8f9@larksuite.com>"
        o = email.message_from_bytes(ORIG.replace(b"<abc@cust.vn>", long_id.encode()), policy=policy.default)
        msg = glintmail.build_message("<div>x</div>", [("", "linh@cust.vn")], [], "Re: x", o, "reply", signature_html=SIG)
        raw = msg.as_bytes(policy=glintmail.OUT_POLICY)
        self.assertIn(b"In-Reply-To: " + long_id.encode(), raw)
        self.assertNotIn(b"=?utf-8?q?=3C", raw)

    def test_check_catches_missing_cc_and_bad_table(self):
        o = orig()
        msg = glintmail.build_message("<table><tr><td>a</td><td>b</td><td>—</td></tr></table>",
                                  [("", "linh@cust.vn")], [], "Re: x", o, "reply", signature_html=SIG)
        m = email.message_from_bytes(msg.as_bytes(policy=glintmail.OUT_POLICY), policy=policy.default)
        problems = " ".join(glintmail.check_message(m, reply=True))
        self.assertIn("boss@example.com", problems)
        self.assertIn("word-break", problems)
        self.assertIn("pixel width", problems)
        self.assertIn("blank", problems)

    def test_check_no_signature(self):
        o = orig()
        msg = glintmail.build_message("<div>x</div>", [("", "linh@cust.vn")], [("", "boss@example.com")], "Re: x",
                                  o, "reply", signature_html="")
        m = email.message_from_bytes(msg.as_bytes(policy=glintmail.OUT_POLICY), policy=policy.default)
        self.assertIn("no signature", glintmail.check_message(m, reply=True))

    def test_forward_keeps_attachments(self):
        o = email.message_from_bytes(ORIG.replace(b"--B--", b"--B\r\nContent-Type: application/pdf\r\n"
                                                  b"Content-Disposition: attachment; filename=\"a.pdf\"\r\n"
                                                  b"Content-Transfer-Encoding: base64\r\n\r\nJVBERg==\r\n--B--"),
                                     policy=policy.default)
        msg = glintmail.build_message("<div>pls</div>", [("", "x@y.z")], [], "Fw: x", o, "forward", signature_html=SIG)
        self.assertEqual([p.get_filename() for p in glintmail.attachments(msg)], ["a.pdf"])


def parse(raw):
    return email.message_from_bytes(raw, policy=policy.default)


def built(msg):
    return parse(msg.as_bytes(policy=glintmail.OUT_POLICY))


class Charsets(unittest.TestCase):
    """A GBK-only character in a name labelled GB2312 must not turn into �."""

    def test_gb2312_label_with_gbk_character(self):
        m = parse(b"From: =?GB2312?B?s8KGtA==?= <rose@x.cn>\r\nTo: me@example.com\r\nSubject: s\r\n\r\nx\r\n")
        self.assertEqual(glintmail.hdr(m, "From"), "陈喆 <rose@x.cn>")
        to, _ = glintmail.reply_recipients(m, False, "me@example.com")
        self.assertEqual(to, [("陈喆", "rose@x.cn")])
        self.assertIn("陈喆", glintmail.quote_block(m))

    def test_gb2312_body(self):
        m = parse(b"From: a@b.c\r\nSubject: s\r\nContent-Type: text/plain; charset=gb2312\r\n"
                  b"Content-Transfer-Encoding: 8bit\r\n\r\n" + "陈喆你好".encode("gbk") + b"\r\n")
        self.assertEqual(glintmail.body_text(m), "陈喆你好")

    def test_raw_8bit_gbk_headers_and_filename(self):
        raw = (b"From: " + "陈喆".encode("gbk") + b" <z@x.cn>\r\nSubject: " + "报价".encode("gbk") +
               b"\r\nMIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary=\"B\"\r\n\r\n--B\r\n"
               b"Content-Type: text/plain; charset=utf-8\r\n\r\nhi\r\n--B\r\nContent-Type: application/pdf\r\n"
               b"Content-Disposition: attachment; filename=\"" + "报价.pdf".encode("gbk") + b"\"\r\n\r\nx\r\n--B--\r\n")
        m = parse(raw)
        self.assertEqual(glintmail.hdr(m, "From"), "陈喆 <z@x.cn>")
        self.assertEqual(glintmail.hdr(m, "Subject"), "报价")
        self.assertEqual([glintmail.fname(p) for p in glintmail.attachments(m)], ["报价.pdf"])

    def test_big5(self):
        m = parse(b"From: a@b.c\r\nSubject: =?big5?B?" + __import__("base64").b64encode("碁€".encode("cp950")) +
                  b"?=\r\n\r\nx\r\n")
        self.assertEqual(glintmail.hdr(m, "Subject"), "碁€")

    def test_unknown_charset_does_not_crash(self):
        m = parse(b"From: a@b.c\r\nSubject: s\r\nContent-Type: text/plain; charset=unknown-8bit\r\n\r\n"
                  + "Chào anh".encode("utf-8") + b"\r\n")
        self.assertEqual(glintmail.body_text(m), "Chào anh")

    def test_vietnamese_nfc(self):
        decomposed = "Trả lời: Order 1"
        self.assertEqual(glintmail.bare_subject(decomposed), "order 1")

    def test_broken_name_falls_back_to_bare_address(self):
        to, cc = glintmail.clean_recipients([("赵�B", "rose@x.cn")], [], set())
        self.assertEqual(to, [("", "rose@x.cn")])


class AttachedMail(unittest.TestCase):
    RAW = (b"From: a@b.c\r\nTo: me@example.com\r\nSubject: s\r\nMIME-Version: 1.0\r\n"
           b"Content-Type: multipart/mixed; boundary=\"O\"\r\n\r\n--O\r\nContent-Type: text/plain\r\n\r\nOUTER TEXT\r\n"
           b"--O\r\nContent-Type: message/rfc822\r\nContent-Disposition: attachment; filename=\"fwd.eml\"\r\n\r\n"
           b"From: x@y.z\r\nSubject: inner\r\nMIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary=\"I\"\r\n\r\n"
           b"--I\r\nContent-Type: text/html\r\n\r\n<p>INNER</p>\r\n--I\r\nContent-Type: application/pdf\r\n"
           b"Content-Disposition: attachment; filename=\"inner.pdf\"\r\n\r\nx\r\n--I--\r\n--O--\r\n")

    def test_body_and_attachments_stay_outside(self):
        m = parse(self.RAW)
        plain, html = glintmail.bodies(m)
        self.assertIn("OUTER TEXT", plain)
        self.assertEqual(html, "")
        self.assertEqual([glintmail.fname(p) for p in glintmail.attachments(m)], ["fwd.eml"])
        self.assertIn(b"inner.pdf", glintmail.part_bytes(glintmail.attachments(m)[0]))

    def test_forward_keeps_the_eml(self):
        msg = glintmail.build_message("<div>pls</div>", [("", "x@y.z")], [], "Fw: s", parse(self.RAW), "forward",
                                  signature_html=SIG)
        self.assertEqual([glintmail.fname(p) for p in glintmail.attachments(built(msg))], ["fwd.eml"])

    def test_pdf_with_content_id_is_a_file(self):
        raw = ORIG.replace(b"--B--", b"--B\r\nContent-Type: application/pdf; name=\"spec.pdf\"\r\n"
                           b"Content-ID: <p1>\r\nContent-Transfer-Encoding: base64\r\n\r\nJVBERg==\r\n--B--")
        msg = glintmail.build_message("<div>pls</div>", [("", "x@y.z")], [], "Fw: x", parse(raw), "forward",
                                  signature_html=SIG)
        self.assertEqual([glintmail.fname(p) for p in glintmail.attachments(built(msg))], ["spec.pdf"])


class Safety(unittest.TestCase):
    def test_replace_only_takes_drafts(self):
        with self.assertRaises(SystemExit):
            glintmail.drafts_only("inbox:9255", "--replace")
        self.assertEqual(glintmail.drafts_only("drafts:3", "--replace"), ("Drafts", 3))

    def test_parse_people(self):
        self.assertEqual(glintmail.parse_people('"Doe, Jane" <Jane@X.com>; b@c.d'), [("Doe, Jane", "jane@x.com"),
                                                                                ("", "b@c.d")])
        with self.assertRaises(SystemExit):
            glintmail.parse_people("not an address")

    def test_check_catches_garble_placeholder_and_missing_attachment(self):
        msg = glintmail.build_message("<div>Dear [Name],</div><div>Please find attached 赵�B.</div>",
                                  [("", "linh@cust.vn")], [("", "boss@example.com")], "Re: x", orig(), "reply",
                                  signature_html=SIG)
        problems = " ".join(glintmail.check_message(built(msg), reply=False))
        self.assertIn("garbled", problems)
        self.assertIn("[Name]", problems)
        self.assertIn("mentions an attachment", problems)
        self.assertNotIn("mentions an attachment",
                         " ".join(glintmail.check_message(built(msg), reply=True, attach_ok=True)))

    def test_long_to_line_folds(self):
        to = [("", "person%02d@example-company.com.vn" % i) for i in range(40)]
        raw = glintmail.build_message("<div>x</div>", to, [], "Re: x", signature_html=SIG).as_bytes(policy=glintmail.OUT_POLICY)
        self.assertLessEqual(max(len(x) for x in raw.split(b"\r\n")), 998)

    def test_references_fall_back_to_in_reply_to(self):
        o = parse(ORIG.replace(b"References: <root@cust.vn>\r\n", b"In-Reply-To: <root@cust.vn>\r\n"))
        m = built(glintmail.build_message("<div>x</div>", [("", "a@b.c")], [], "Re: x", o, "reply", signature_html=SIG))
        self.assertEqual(m["References"], "<root@cust.vn> <abc@cust.vn>")

    def test_quote_strips_foreign_charset_meta_and_utc_date(self):
        o = parse(ORIG.replace(b"<p>Please", b"<html><head><meta charset=gb2312></head><body><p>Please")
                  .replace(b"+0800", b"-0000"))
        q = glintmail.quote_block(o)
        self.assertNotIn("gb2312", q.lower())
        self.assertIn("16:10", q)        # 08:10 UTC shown as 16:10 at +08

    def test_bodystructure_continuation_charset_and_cut_names(self):
        blob = (b'("APPLICATION" "PDF" ("NAME" "COMMERCIAL INVOICE INV-0006.pd") NIL NIL "BASE64" 1 NIL '
                b'("ATTACHMENT" ("FILENAME" "COMMERCIAL INVOICE INV-0006.pdf"))) '
                b'("APPLICATION" "PDF" NIL NIL NIL "BASE64" 1 NIL ("ATTACHMENT" ("filename*0*" "utf-8\'\'%E6%8A%A5" '
                b'"filename*1*" "%E4%BB%B7.pdf"))) '
                b'("APPLICATION" "PDF" NIL NIL NIL "BASE64" 1 NIL ("ATTACHMENT" ("FILENAME*" "gb2312\'\'%B3%C2%86%B4.pdf")))')
        self.assertEqual(glintmail.bs_names(blob), ["COMMERCIAL INVOICE INV-0006.pdf", "报价.pdf", "陈喆.pdf"])

    def test_already_sent_log(self):
        import tempfile
        old = glintmail.CFG.d["data_dir"]
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        try:
            self.assertIsNone(glintmail.already_sent("<a@b>"))
            glintmail.log_sent("<a@b>", "Re: x")
            self.assertTrue(glintmail.already_sent("<a@b>"))
            self.assertIsNone(glintmail.already_sent("<c@b>"))
        finally:
            glintmail.CFG.d["data_dir"] = old

    def test_in_folder_matches_exmail_rewritten_id(self):
        class M:
            def select(self, *a, **k):
                return "OK", [b"1"]

            def response(self, k):
                return k, [b"1"]

            def uid(self, cmd, *a):
                if cmd == "SEARCH":
                    return "OK", [b"5"]
                return "OK", [(b"5 (UID 5 BODY[HEADER.FIELDS (MESSAGE-ID)] {60}",
                               b"Message-ID: <E7A71F8638388FB7+1794.47644@example.com>\r\n\r\n"), b")"]
        self.assertTrue(glintmail.in_folder(M(), "Sent Messages", "<1794.47644@example.com>"))
        self.assertFalse(glintmail.in_folder(M(), "Sent Messages", "<94.47644@example.com>x"))

    def test_safe_unique_names(self):
        used = set()
        self.assertEqual(glintmail.safe_name("CON.pdf"), "_CON.pdf")
        a = glintmail.unique_path("d", "image.png", used)
        b = glintmail.unique_path("d", "image.png", used)
        self.assertNotEqual(a, b)
        self.assertTrue(b.endswith("image (2).png"))


class Index(unittest.TestCase):
    def test_trigram_search_chinese(self):
        c = sqlite3.connect(":memory:")
        c.execute("create virtual table fts using fts5(x, tokenize='trigram')")
        c.execute("insert into fts values('回复： Fw: PO-1234-088 北京ABC项目 李明')")
        self.assertEqual(c.execute("select count(*) from fts where fts match '\"北京ABC\"'").fetchone()[0], 1)

    def test_search_offline_uses_index(self):
        old_dir, old_imap = glintmail.CFG.d["data_dir"], glintmail.imap
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        def no_network():
            raise OSError("network is unreachable")
        glintmail.imap = no_network
        try:
            with contextlib.redirect_stderr(io.StringIO()) as err:
                c = glintmail.quick_sync()
            self.assertIn("showing the index as it is", err.getvalue())
            c.close()
        finally:
            glintmail.imap = old_imap
            shutil.rmtree(glintmail.CFG.d["data_dir"], ignore_errors=True)
            glintmail.CFG.d["data_dir"] = old_dir


class FakeIMAP:
    """Stands in for the server: keeps what was asked, says OK."""
    def __init__(self, folders, caps=("IMAP4REV1", "MOVE", "UIDPLUS")):
        self.folders, self.capabilities, self.calls = list(folders), caps, []

    def list(self):
        return "OK", [('(\\HasNoChildren) "/" "%s"' % glintmail.mutf7(f)).encode() for f in self.folders]

    def select(self, name, readonly=True):
        self.calls.append(("select", name, readonly))
        return "OK", [b"1"]

    def response(self, code):
        return code, [b"1"]

    def uid(self, *args):
        self.calls.append(("uid",) + args)
        return "OK", [b""]

    def create(self, name):
        self.calls.append(("create", name))
        return "OK", [b""]

    def expunge(self):
        self.calls.append(("expunge",))
        return "OK", [b""]

    def logout(self):
        pass


class ListMarkMove(unittest.TestCase):
    """search / list with filters only, the total note, mark, move, archive, folders."""
    SERVER = ["INBOX", "Sent Messages", "Drafts", "Deleted Messages", "Junk", "其他文件夹", "其他文件夹/2025归档"]

    def setUp(self):
        self.old_dir, self.old_imap = glintmail.CFG.d["data_dir"], glintmail.imap
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        self.c = glintmail.db()
        self.fake = FakeIMAP(self.SERVER)
        glintmail.imap = lambda: self.fake
        self.add("INBOX", 1, "Linh <linh@cust.vn>", "Order 12", seen=0, atts="po.pdf")
        self.add("INBOX", 2, "Hoa <hoa@partner.vn>", "Drawing", flagged=1)
        self.add("INBOX", 3, "Linh <linh@cust.vn>", "Thanks", flagged=1, atts="a.dwg")
        self.add("Junk", 4, "Spam <win@spam.example>", "You won", seen=0)
        self.c.commit()

    def tearDown(self):
        self.c.close()
        glintmail.imap = self.old_imap
        shutil.rmtree(glintmail.CFG.d["data_dir"], ignore_errors=True)
        glintmail.CFG.d["data_dir"] = self.old_dir

    def add(self, folder, uid, frm, subject, seen=1, flagged=0, atts=""):
        cur = self.c.execute(
            "insert into msgs(folder,uidv,uid,msgid,irt,refs,ts,frm,to_,cc,subject,atts,body,seen,flagged,answered,"
            "has_body) values(?,1,?,?,'','',?,?,'me@example.com','',?,?,'',?,?,0,1)",
            (folder, uid, "<%d@x>" % uid, 1700000000 + uid, frm, subject, atts, seen, flagged))
        self.c.execute("insert into fts(rowid,subject,frm,to_,atts,body) values(?,?,?,?,?,'')",
                       (cur.lastrowid, subject, frm, "me@example.com", atts))

    def run_cmd(self, *argv):
        """(stdout, stderr) of one command; a refusal comes back as SystemExit."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            a = glintmail.parser().parse_args(list(argv))
            a.fn(a)
        return out.getvalue(), err.getvalue()

    def row(self, folder, uid):
        return self.c.execute("select * from msgs where folder=? and uid=?", (folder, uid)).fetchone()

    def test_a_new_draft_goes_into_the_index_and_cache_at_once(self):
        """#175: the app opens a draft the command just saved without a sync or a fetch of its own."""
        self.fake._sel = ("Drafts", False, 7)
        synced = []
        with mock.patch.object(glintmail, "sync_headers", lambda m, c, folder: synced.append(folder)):
            glintmail.keep_draft(self.fake, 42, b"Subject: hi\r\n\r\nbody")
        self.assertEqual(synced, ["Drafts"])
        self.assertEqual(glintmail.cache_get(glintmail.cache_path("Drafts", 7, 42)), b"Subject: hi\r\n\r\nbody")
        self.fake._sel = ("INBOX", True, 7)              # not the drafts folder open: nothing is guessed
        with mock.patch.object(glintmail, "sync_headers", lambda *a: synced.append("x")):
            glintmail.keep_draft(self.fake, 43, b"x")
        self.assertIsNone(glintmail.cache_get(glintmail.cache_path("Drafts", 7, 43)))
        self.assertEqual(synced, ["Drafts"])

    def test_reply_or_forward_marks_the_original_read(self):
        reply = EmailMessage()
        reply["Subject"], reply["In-Reply-To"] = "Re: Order 12", "<1@x>"
        glintmail.mark_original(self.fake, reply)
        r = self.c.execute("select seen, answered from msgs where uid=1").fetchone()
        self.assertEqual((r["seen"], r["answered"]), (1, 1))
        self.assertIn(("uid", "STORE", "1", "+FLAGS", "(\\Answered \\Seen)"), self.fake.calls)
        fw = EmailMessage()
        fw["Subject"] = "Fw: You won"
        fw.set_content("---------- Forwarded message ----------")
        with mock.patch.object(glintmail, "forward_source", lambda m: "<4@x>"):
            glintmail.mark_original(self.fake, fw)
        r = self.c.execute("select seen, forwarded from msgs where uid=4").fetchone()
        self.assertEqual((r["seen"], r["forwarded"]), (1, 1))
        self.assertIn(("uid", "STORE", "4", "+FLAGS", "(\\Seen)"), self.fake.calls)

    def test_new_mail_gets_its_text_in_the_same_pass(self):
        """#145: the newest mails a sync added get their text on the sync's connection, older ones wait."""
        after = glintmail.max_id(self.c, "INBOX")
        for uid in (5, 6, 7):
            self.add("INBOX", uid, "Linh <linh@cust.vn>", "New %d" % uid)
        self.c.execute("update msgs set has_body=0 where uid in (1, 5, 6, 7)")
        self.c.commit()
        asked = []

        def fetch(m, folder, uids):
            asked.append(list(uids))
            return {u: b"Subject: x\r\n\r\nHello number %d" % u for u in uids}

        with mock.patch.object(glintmail, "fetch_bodies_on", fetch):
            self.assertEqual(glintmail.fetch_new_bodies(self.fake, self.c, "INBOX", after, limit=2), 2)
            self.assertEqual(glintmail.fetch_new_bodies(self.fake, self.c, "INBOX", glintmail.max_id(self.c, "INBOX")), 0)
        self.assertEqual(asked, [[7, 6]])                       # newest first, only the new ones, one call
        self.assertIn("Hello number 7", self.row("INBOX", 7)["body"])
        self.assertEqual([self.row("INBOX", u)["has_body"] for u in (1, 5, 6, 7)], [0, 0, 1, 1])

    def test_search_needs_a_word_or_a_filter(self):
        with self.assertRaises(SystemExit) as e:
            self.run_cmd("search", "--no-sync")
        self.assertIn("give a word or a filter", str(e.exception))

    def test_search_with_filters_only(self):
        ids = lambda *argv: [r["id"] for r in json.loads(self.run_cmd("search", "--no-sync", "--json", *argv)[0])]
        self.assertEqual(ids("--unread"), ["inbox:1"])                       # the unread junk mail is left out
        self.assertEqual(ids("--starred"), ["inbox:3", "inbox:2"])
        self.assertEqual(ids("--from", "linh", "--att"), ["inbox:3", "inbox:1"])
        self.assertEqual(ids("--from", "linh", "--starred", "--att"), ["inbox:3"])
        self.assertEqual(ids("--folder", "junk"), ["junk:4"])
        self.assertEqual(ids("won"), [])
        self.assertEqual(ids("won", "--folder", "junk"), ["junk:4"])

    def test_list_says_the_total_when_cut(self):
        out, _ = self.run_cmd("list", "--no-sync", "--limit", "2")
        self.assertIn("(showing the newest 2 of 3; --limit 3 shows all)", out)
        self.assertNotIn("inbox:1 ", out)
        out, _ = self.run_cmd("list", "--no-sync", "--limit", "3")
        self.assertNotIn("showing the newest", out)
        out, err = self.run_cmd("list", "--no-sync", "--limit", "2", "--json")
        self.assertEqual(len(json.loads(out)), 2)                           # the JSON stays a plain list
        self.assertIn("(showing the newest 2 of 3", err)

    def test_mark(self):
        out, _ = self.run_cmd("mark", "inbox:1", "inbox:2", "--read", "--star")
        self.assertEqual(out.strip(), "marked 2 mails read and starred")
        self.assertIn(("select", glintmail.q("INBOX"), False), self.fake.calls)
        self.assertIn(("uid", "STORE", "1,2", "+FLAGS.SILENT", "(\\Seen)"), self.fake.calls)
        self.assertIn(("uid", "STORE", "1,2", "+FLAGS.SILENT", "(\\Flagged)"), self.fake.calls)
        self.assertEqual([(self.row("INBOX", u)["seen"], self.row("INBOX", u)["flagged"]) for u in (1, 2)], [(1, 1)] * 2)
        out, _ = self.run_cmd("mark", "inbox:3", "--unread", "--unstar")
        self.assertEqual(out.strip(), "marked 1 mail unread and not starred")
        self.assertIn(("uid", "STORE", "3", "-FLAGS.SILENT", "(\\Seen)"), self.fake.calls)
        self.assertEqual((self.row("INBOX", 3)["seen"], self.row("INBOX", 3)["flagged"]), (0, 0))

    def test_mark_refusals(self):
        with self.assertRaises(SystemExit) as e:
            self.run_cmd("mark", "inbox:1")
        self.assertIn("say what to mark", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            self.run_cmd("mark", "inbox:99", "--read")
        self.assertIn("no such mail in the index: inbox:99", str(e.exception))
        self.assertEqual(self.fake.calls, [])                               # nothing reached the server

    def test_move_to_a_server_folder(self):
        dest = "其他文件夹/2025归档"
        out, _ = self.run_cmd("move", "inbox:1", "inbox:3", "--to", dest)
        self.assertIn("moved 2 mails to " + dest, out)
        self.assertIn('glintmail list --folder ' + dest, out)                 # not a synced folder: say how to see them
        self.assertIn(("uid", "MOVE", "1,3", glintmail.q(dest)), self.fake.calls)
        self.assertFalse([c for c in self.fake.calls if c[0] == "create"])
        self.assertIsNone(self.row("INBOX", 1))
        self.assertIsNotNone(self.row("INBOX", 2))

    def test_move_without_the_move_command(self):
        self.fake.capabilities = ("IMAP4REV1", "UIDPLUS")
        self.run_cmd("move", "junk:4", "--to", "inbox")
        calls = [c for c in self.fake.calls if c[0] == "uid"]
        self.assertEqual(calls, [("uid", "COPY", "4", glintmail.q("INBOX")),
                                 ("uid", "STORE", "4", "+FLAGS.SILENT", "(\\Deleted)"), ("uid", "EXPUNGE", "4")])
        self.assertIsNone(self.row("Junk", 4))

    def test_move_refusals(self):
        for to in ("trash", "Deleted Messages"):
            with self.assertRaises(SystemExit) as e:
                self.run_cmd("move", "inbox:1", "--to", to)
            self.assertIn("glintmail trash <ids> --yes", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            self.run_cmd("move", "inbox:1", "--to", "Nowhere")
        self.assertIn("no folder 'Nowhere' on the server", str(e.exception))
        with self.assertRaises(SystemExit) as e:
            self.run_cmd("move", "inbox:1")
        self.assertIn("say where to", str(e.exception))
        self.assertFalse([c for c in self.fake.calls if c[0] in ("uid", "create")])
        self.assertIsNotNone(self.row("INBOX", 1))

    def test_archive_makes_the_folder_once(self):
        out, _ = self.run_cmd("archive", "inbox:2")
        self.assertIn("moved 1 mail to Archive", out)
        self.assertIn(("create", glintmail.q("Archive")), self.fake.calls)
        self.assertIn(("uid", "MOVE", "2", glintmail.q("Archive")), self.fake.calls)
        self.fake.folders.append("Archive")
        self.fake.calls.clear()
        self.run_cmd("archive", "inbox:3")
        self.assertFalse([c for c in self.fake.calls if c[0] == "create"])

    def test_folders(self):
        rows = {d["folder"]: d for d in json.loads(self.run_cmd("folders", "--json")[0])}
        self.assertEqual(list(rows), self.SERVER)
        self.assertEqual(rows["INBOX"], {"folder": "INBOX", "short": "inbox", "indexed": 3, "unread": 1, "synced": True})
        self.assertEqual((rows["Junk"]["short"], rows["Junk"]["unread"], rows["Junk"]["synced"]), ("junk", 1, False))
        self.assertIsNone(rows["其他文件夹/2025归档"]["short"])
        out, _ = self.run_cmd("folders")
        self.assertIn("(indexed only when asked for)", out)


class ReplyForwardMarks(unittest.TestCase):
    def setUp(self):
        self.old = glintmail.CFG.d["data_dir"]
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        self.c = glintmail.db()

    def tearDown(self):
        self.c.close()
        shutil.rmtree(glintmail.CFG.d["data_dir"], ignore_errors=True)
        glintmail.CFG.d["data_dir"] = self.old

    def add(self, folder, uid, msgid, subject, fwd="", irt=""):
        self.c.execute("insert into msgs(folder,uidv,uid,msgid,irt,refs,ts,frm,to_,cc,subject,atts,body,seen,"
                       "flagged,answered,has_body,fwd) values(?,1,?,?,?,'',?,'','','',?,'','',1,0,0,1,?)",
                       (folder, uid, msgid, irt, uid, subject, fwd))

    def flag(self, msgid):
        return self.c.execute("select forwarded from msgs where msgid=?", (msgid,)).fetchone()[0]

    def test_forward_carries_source_reply_does_not(self):
        o = orig()
        fw = glintmail.build_message("<div>x</div>", [("", "a@b.c")], [], "Fw: x", o, "forward")
        self.assertEqual(fw[glintmail.FWD_HEADER], "<abc@cust.vn>")
        self.assertEqual(glintmail.forward_source(fw), "<abc@cust.vn>")
        re_ = glintmail.build_message("<div>x</div>", [("", "a@b.c")], [], "Re: x", o, "reply")
        self.assertIsNone(re_[glintmail.FWD_HEADER])
        self.assertEqual(glintmail.forward_source(re_), "")

    def test_wecom_forward_with_in_reply_to(self):
        m = email.message_from_bytes(b"Subject: =?utf-8?b?6L2s5Y+R77yaIHg=?=\r\nIn-Reply-To: <o@x>\r\n\r\nx",
                                     policy=policy.default)
        self.assertEqual(glintmail.forward_source(m), "<o@x>")

    def test_only_sent_forwards_mark_the_original(self):
        sent, drafts = glintmail.CFG.folders["sent"], glintmail.CFG.folders["drafts"]
        for i, mid in enumerate(("<a@x>", "<b@x>", "<c@x>"), 1):
            self.add("INBOX", i, mid, "hello")
        self.add(sent, 10, "<s1@x>", "Fw: hello", fwd="<a@x>")
        self.add(drafts, 11, "<d1@x>", "Fw: hello", fwd="<b@x>")              # not sent yet
        self.add("INBOX", 12, "<i1@x>", "Fw: hello", fwd="<c@x>", irt="<c@x>")  # someone else's forward
        glintmail.mark_forwarded(self.c)
        self.assertEqual([self.flag(m) for m in ("<a@x>", "<b@x>", "<c@x>")], [1, 0, 0])

    def test_list_shows_marks(self):
        r = {"answered": 1, "forwarded": 1}
        self.assertEqual(glintmail.marks(r), "↩→")
        self.assertEqual(glintmail.marks({"answered": 0, "forwarded": 0}), "  ")
        self.add("INBOX", 1, "<a@x>", "hello")
        self.c.execute("update msgs set forwarded=1")
        row = self.c.execute("select * from msgs").fetchone()
        self.assertTrue(glintmail.row_out(row)["forwarded"])

    def test_old_index_gets_the_columns(self):
        self.c.close()
        path = os.path.join(glintmail.CFG.home, "index.db")
        os.remove(path)
        old = sqlite3.connect(path)
        old.execute("create table msgs(id integer primary key, folder text, uidv integer, uid integer, msgid text, "
                    "irt text, refs text, ts integer, frm text, to_ text, cc text, subject text, atts text, "
                    "body text, seen int, flagged int, answered int, size int default 0, has_body int default 0, "
                    "unique(folder, uidv, uid))")
        old.execute("insert into msgs(folder,uidv,uid,msgid,irt,subject) values('INBOX',1,1,'<o@x>','','hi')")
        old.execute("insert into msgs(folder,uidv,uid,msgid,irt,subject) values(?,1,2,'<s@x>','<o@x>','转发: hi')",
                    (glintmail.CFG.folders["sent"],))
        old.commit()
        old.close()
        self.c = glintmail.db()
        self.assertEqual(self.flag("<o@x>"), 1)


class OctetImages(unittest.TestCase):
    RAW = ORIG.replace(b"Content-Type: image/png\r\n",
                       b"Content-Type: application/octet-stream; name=\"image001.png\"\r\n")

    def test_octet_stream_body_image_kept_in_reply(self):
        o = email.message_from_bytes(self.RAW, policy=policy.default)
        part = [p for p in o.walk() if p.get("Content-ID")][0]
        self.assertTrue(glintmail.is_inline(part))
        self.assertEqual(glintmail.attachments(o), [])
        msg = glintmail.build_message("<div>x</div>", [("", "a@b.c")], [], "Re: x", o, "reply")
        imgs = [p for p in msg.walk() if p.get("Content-ID")]
        self.assertEqual(len(imgs), 1)
        self.assertEqual(imgs[0].get_content_type(), "image/png")

    def test_octet_stream_without_name_sniffed(self):
        raw = ORIG.replace(b"Content-Type: image/png\r\n", b"Content-Type: application/octet-stream\r\n")
        o = email.message_from_bytes(raw, policy=policy.default)
        part = [p for p in o.walk() if p.get("Content-ID")][0]
        self.assertEqual(glintmail.image_type(part), "image/png")

    def test_pdf_with_content_id_is_still_a_file(self):
        raw = ORIG.replace(b"Content-Type: image/png\r\n",
                           b"Content-Type: application/octet-stream; name=\"po.pdf\"\r\n").replace(
            b"iVBORw0KGgo=", b"JVBERi0xLjQ=")
        o = email.message_from_bytes(raw, policy=policy.default)
        part = [p for p in o.walk() if p.get("Content-ID")][0]
        self.assertFalse(glintmail.is_inline(part))


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class Update(unittest.TestCase):
    """update against a local remote: check, update, self-test rollback, gates, rollback."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.remote = os.path.join(self.tmp, "remote")
        self.app = os.path.join(self.tmp, "app")
        os.makedirs(self.remote)
        self.git(self.remote, "init", "-q", "-b", "main")
        self.write_version("0.3.0")
        self.commit(self.remote, "First")
        subprocess.run(["git", "clone", "-q", self.remote, self.app], check=True)
        self.old = (glintmail.CFG, os.environ.get("GLINTMAIL_UPDATE_REMOTE"), glintmail.self_test)
        glintmail.CFG = glintmail.Cfg(dict(glintmail.DEFAULTS, data_dir=os.path.join(self.tmp, "data")))
        os.environ["GLINTMAIL_UPDATE_REMOTE"] = self.remote
        glintmail.self_test = lambda repo: (True, "")

    def tearDown(self):
        glintmail.CFG, remote, glintmail.self_test = self.old
        if remote is None:
            os.environ.pop("GLINTMAIL_UPDATE_REMOTE", None)
        else:
            os.environ["GLINTMAIL_UPDATE_REMOTE"] = remote

    def git(self, repo, *args):
        return subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@t"] + list(args),
                              check=True, capture_output=True, text=True).stdout.strip()

    def write_version(self, v):
        with open(os.path.join(self.remote, "glintmail.py"), "w") as f:
            f.write('__version__ = "%s"\n' % v)

    def commit(self, repo, msg):
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", msg)

    def release(self, v, msg):
        self.write_version(v)
        self.commit(self.remote, msg)

    def head(self):
        return self.git(self.app, "rev-parse", "HEAD")

    def test_a_check_from_before_the_clone_moved_is_not_offered(self):
        old, glintmail.APP_DIR = glintmail.APP_DIR, self.app
        try:
            found = {"behind": 2, "ahead": 0, "sha": "new", "head": self.head(), "version": "0.3.1"}
            glintmail.update_state({"latest": found})
            self.assertEqual(glintmail.update_waiting()["version"], "0.3.1")
            glintmail.update_state({"latest": dict(found, head="where the clone was before")})
            self.assertIsNone(glintmail.update_waiting())
            with contextlib.redirect_stdout(io.StringIO()) as out:
                glintmail.cmd_status(None)
            self.assertNotIn("update_available", json.loads(out.getvalue()))
        finally:
            glintmail.APP_DIR = old

    def test_current_then_available_then_updated(self):
        self.assertEqual(glintmail.do_update(self.app)["state"], "current")
        self.release("0.3.1", "Faster search")
        r = glintmail.do_update(self.app, check_only=True)
        self.assertEqual((r["state"], r["current"], r["version"], r["notes"]),
                         ("available", "0.3.0", "0.3.1", ["Faster search"]))
        r = glintmail.do_update(self.app)
        self.assertEqual(r["state"], "updated")
        self.assertEqual(self.head(), self.git(self.remote, "rev-parse", "HEAD"))
        self.assertEqual(glintmail.update_state()["previous"]["version"], "0.3.0")
        with open(os.path.join(glintmail.CFG.home, "logs", "update.log")) as f:
            self.assertIn("updated to 0.3.1", f.read())

    def test_failed_self_test_puts_old_version_back(self):
        before = self.head()
        self.release("0.3.1", "Broken")
        glintmail.self_test = lambda repo: (False, "SyntaxError")
        r = glintmail.do_update(self.app)
        self.assertEqual(r["state"], "failed")
        self.assertIn("put back", r["reason"])
        self.assertEqual(self.head(), before)
        self.assertEqual(self.git(self.app, "status", "--porcelain"), "")

    def test_refuses_local_changes_and_local_commits(self):
        self.release("0.3.1", "New")
        with open(os.path.join(self.app, "glintmail.py"), "a") as f:
            f.write("# mine\n")
        r = glintmail.do_update(self.app)
        self.assertEqual(r["state"], "refused")
        self.assertIn("changed files", r["reason"])
        self.commit(self.app, "Local")
        r = glintmail.do_update(self.app)
        self.assertEqual(r["state"], "refused")
        self.assertIn("not on the remote", r["reason"])

    def test_refuses_while_another_command_runs(self):
        self.release("0.3.1", "New")
        d = os.path.join(glintmail.CFG.home, "run")
        os.makedirs(d)
        marker = os.path.join(d, "999999-send.lock")
        f = open(marker, "a+")
        self.assertTrue(glintmail.try_lock(f))
        r = glintmail.do_update(self.app)
        self.assertEqual(r["state"], "refused")
        self.assertIn("send", r["reason"])
        glintmail.unlock(f)
        f.close()
        self.assertEqual(glintmail.busy_commands(), [])        # stale marker is cleaned up
        self.assertFalse(os.path.exists(marker))
        self.assertEqual(glintmail.do_update(self.app)["state"], "updated")

    def test_rollback_and_skip(self):
        before = self.head()
        self.release("0.3.1", "New")
        self.assertEqual(glintmail.do_update(self.app)["state"], "updated")
        new = self.head()
        r = glintmail.do_rollback(self.app)
        self.assertEqual((r["state"], r["current"], r["was"]), ("rolled_back", "0.3.0", "0.3.1"))
        self.assertEqual(self.head(), before)
        self.assertEqual(glintmail.update_state()["skip"], new)
        self.assertEqual(glintmail.do_rollback(self.app)["state"], "refused")

    def test_no_rollback_to_a_version_without_glintmail_py(self):
        os.rename(os.path.join(self.remote, "glintmail.py"), os.path.join(self.remote, "other.py"))
        self.commit(self.remote, "No glintmail.py")
        self.git(self.app, "pull", "-q")
        self.git(self.remote, "mv", "other.py", "glintmail.py")
        self.release("0.4.0", "Back")
        self.assertEqual(glintmail.do_update(self.app)["state"], "updated")
        r = glintmail.do_rollback(self.app)
        self.assertEqual(r["state"], "refused")
        self.assertIn("no glintmail.py", r["reason"])

    def test_bad_remote_fails_quietly(self):
        os.environ["GLINTMAIL_UPDATE_REMOTE"] = os.path.join(self.tmp, "nowhere")
        r = glintmail.do_update(self.app)
        self.assertEqual(r["state"], "failed")
        self.assertIn("pull --ff-only", r["by_hand"])



class TextFixes(unittest.TestCase):
    """A base64 text cut mid-way, Tencent's entities in plain text, and the one-time repair of old rows."""
    TEXT = "Dear Ms. Linh, thank you for the order. We will ship the goods next week as agreed."

    def cut_mail(self, keep):
        b64 = base64.b64encode(self.TEXT.encode()).decode()[:keep]
        return email.message_from_bytes(
            ("From: a@b.c\r\nContent-Type: text/plain; charset=utf-8\r\n"
             "Content-Transfer-Encoding: base64\r\n\r\n" + b64).encode(), policy=policy.default)

    def test_base64_text_cut_one_character_too_far_is_read(self):
        msg = self.cut_mail(61)                 # 61 % 4 == 1: the email module gives it back undecoded
        self.assertEqual(glintmail.b64_cut(msg), self.TEXT.encode()[:45])
        self.assertEqual(glintmail.part_text(msg), self.TEXT[:45])
        self.assertTrue(glintmail.body_text(msg).startswith("Dear Ms. Linh"))

    def test_base64_text_that_is_whole_is_left_alone(self):
        msg = self.cut_mail(60)
        self.assertIsNone(glintmail.b64_cut(msg))
        self.assertEqual(glintmail.part_text(msg), self.TEXT[:45])
        plain = email.message_from_bytes(b"Content-Type: text/plain\r\n\r\nabcde", policy=policy.default)
        self.assertIsNone(glintmail.b64_cut(plain))

    def test_cut_inside_a_character_does_not_fail(self):
        b64 = base64.b64encode("订单已收到，谢谢。".encode()).decode()[:9]     # 6 bytes: two characters
        msg = email.message_from_bytes(
            ("Content-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: base64\r\n\r\n" + b64).encode(),
            policy=policy.default)
        self.assertEqual(glintmail.part_text(msg), "订单")

    def test_entities_in_plain_text(self):
        self.assertEqual(glintmail.plain_text("Hi John,&nbsp;price &gt; 100 &amp; rising"), "Hi John, price > 100 & rising")
        self.assertEqual(glintmail.plain_text("use &lt;b&gt; for bold"), "use &lt;b&gt; for bold")
        self.assertEqual(glintmail.plain_text("no entities here"), "no entities here")

    def test_old_rows_are_repaired_once(self):
        old_dir = glintmail.CFG.d["data_dir"]
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        raw = base64.b64encode((self.TEXT * 2).encode()).decode()

        def add(c, uid, body):
            cur = c.execute(
                "insert into msgs(folder,uidv,uid,msgid,irt,refs,ts,frm,to_,cc,subject,atts,body,seen,flagged,"
                "answered,has_body) values('INBOX',1,?,?,'','',1700000000,'a@b.c','me@example.com','','s','',?,1,0,0,1)",
                (uid, "<%d@x>" % uid, body))
            c.execute("insert into fts(rowid,subject,frm,to_,atts,body) values(?,'s','a@b.c','',\'\',?)",
                      (cur.lastrowid, body))

        def row(c, uid):
            return c.execute("select body, has_body from msgs where uid=?", (uid,)).fetchone()
        try:
            c = glintmail.db()
            add(c, 1, raw)
            add(c, 2, "Hi John,&nbsp;see &gt; below")
            add(c, 3, "A normal text that stays as it is, with enough words to be longer than sixty characters.")
            c.execute("delete from meta where k='body_fix'")       # as an index from 0.8.0 is
            c.commit()
            c.close()
            c = glintmail.db()
            self.assertEqual(tuple(row(c, 1)), ("", 0))            # the next sync reads it again
            self.assertEqual(tuple(row(c, 2)), ("Hi John, see > below", 1))
            self.assertEqual(row(c, 3)["has_body"], 1)
            self.assertTrue(row(c, 3)["body"].startswith("A normal text"))
            self.assertEqual(c.execute("select v from meta where k='body_fix'").fetchone()["v"], "2")
            self.assertTrue(c.execute("select 1 from fts where fts match 'below'").fetchone())
            add(c, 4, raw)
            add(c, 5, "later&nbsp;text")
            c.commit()
            c.close()
            c = glintmail.db()                                        # the mark is there: nothing is touched
            self.assertEqual(tuple(row(c, 4)), (raw, 1))
            self.assertEqual(tuple(row(c, 5)), ("later&nbsp;text", 1))
            c.close()
        finally:
            shutil.rmtree(glintmail.CFG.d["data_dir"], ignore_errors=True)
            glintmail.CFG.d["data_dir"] = old_dir


BIG_STRUCTURE = (b'(("TEXT" "HTML" ("CHARSET" "utf-8") NIL NIL "7BIT" 60 2 NIL NIL NIL) '
                 b'("IMAGE" "PNG" ("NAME" "p.png") "<pic1@x>" NIL "BASE64" 300000 NIL ("ATTACHMENT" ("FILENAME" "p.png")) NIL) '
                 b'("APPLICATION" "PDF" ("NAME" "big.pdf") NIL NIL "BASE64" 400000 NIL ("ATTACHMENT" ("FILENAME" "big.pdf")) NIL) '
                 b'"MIXED" ("BOUNDARY" "B") NIL NIL)')
BIG_PARTS = {
    "HEADER": b"From: Linh <linh@cust.vn>\r\nTo: me@example.com\r\nSubject: Drawing\r\nMIME-Version: 1.0\r\n"
              b"X-Glintmail-Part: 9\r\nContent-Type: multipart/mixed; boundary=\"B\"\r\n\r\n",
    "1.MIME": b"Content-Type: text/html; charset=utf-8\r\n\r\n",
    "1": b"<p>See the picture.</p><img src=\"cid:pic1@x\">",
    "2.MIME": b"Content-Type: image/png; name=\"p.png\"\r\nContent-ID: <pic1@x>\r\n"
              b"Content-Disposition: attachment; filename=\"p.png\"\r\nContent-Transfer-Encoding: base64\r\n\r\n",
    "2": b"iVBORw0KGgo=",
    # the sender's own X-Glintmail-Part must not be taken for ours
    "3.MIME": b"Content-Type: application/pdf; name=\"big.pdf\"\r\nX-Glintmail-Part: 1] BODY[\r\n"
              b"Content-Disposition: attachment; filename=\"big.pdf\"\r\nContent-Transfer-Encoding: base64\r\n\r\n",
    "3": b"JVBERi0xLjQ=",
}


class BigMailServer(FakeIMAP):
    """Answers FETCH for one mail (UID 7) from BIG_STRUCTURE and BIG_PARTS, the way imaplib hands it over."""
    def __init__(self, structure=BIG_STRUCTURE, parts=BIG_PARTS, blind=0):
        super().__init__(["INBOX"])
        self.structure, self.parts, self.blind, self.noops = structure, parts, blind, 0

    def noop(self):
        self.noops += 1
        self.blind = 0                  # now the connection sees the mail that just came in
        return "OK", [b""]

    def uid(self, cmd, *args):
        self.calls.append(("uid", cmd) + args)
        if cmd != "FETCH" or args[0] != "7" or self.blind:
            return "OK", [None]
        if "BODYSTRUCTURE" in args[1]:
            return "OK", [b"1 (UID 7 BODYSTRUCTURE " + self.structure + b")"]
        if args[1] == "(BODY.PEEK[])":
            return "OK", [(b"1 (UID 7 BODY[] {5}", b"whole"), b")"]
        data = []
        for k, name in enumerate(re.findall(r"BODY\.PEEK\[([^\]]+)\]", args[1])):
            lit = self.parts[name]
            data.append((b"%sBODY[%s] {%d}" % (b" " if k else b"1 (UID 7 ", name.encode(), len(lit)), lit))
        return "OK", data + [b")"]

    def fetches(self):
        return [c for c in self.calls if c[:2] == ("uid", "FETCH")]


class LightMail(unittest.TestCase):
    """A big mail without its big files, the single file fetched later, and a mail the connection has not seen yet."""

    def test_structure_is_read(self):
        bs = glintmail.fetch_items([b"1 (UID 7 BODYSTRUCTURE " + BIG_STRUCTURE + b")"], 7)[b"BODYSTRUCTURE"]
        parts, multis = glintmail.leaves(bs)
        self.assertEqual(multis, [""])
        self.assertEqual([p[:3] for p in parts], [("1", "text", "html"), ("2", "image", "png"), ("3", "application", "pdf")])
        self.assertEqual(parts[1][3:], (False, "base64", 300000, "pic1@x"))    # marked as a file: not "shown"
        self.assertEqual(parts[2][5:], (400000, ""))
        self.assertEqual(glintmail.fetch_items([b"1 (UID 8 BODYSTRUCTURE " + BIG_STRUCTURE + b")"], 7), {})

    def test_parse_keeps_literals_and_quotes(self):
        got = glintmail.imap_parse([(b'1 (UID 7 BODY[1.MIME] {5}', b"a (b)"), b' X "q \\"r\\"" NIL)'])
        self.assertEqual(got, [b"1", [b"UID", b"7", b"BODY[1.MIME]", b"a (b)", b"X", b'q "r"', None]])

    def test_single_part_mail_is_not_made_light(self):
        self.assertIsNone(glintmail.leaves(glintmail.imap_parse([b'("TEXT" "PLAIN" NIL NIL NIL "7BIT" 10 1)'])[0]))
        m = BigMailServer(structure=b'("TEXT" "PLAIN" NIL NIL NIL "7BIT" 10 1)')
        self.assertIsNone(glintmail.fetch_light(m, "INBOX", 7))

    def test_big_file_is_left_out_and_the_picture_in_the_body_is_not(self):
        m = BigMailServer()
        raw = glintmail.fetch_light(m, "INBOX", 7)
        msg = glintmail.to_msg(raw)
        self.assertNotIn("X-Glintmail-Part", msg)                     # the one the sender put in the mail header
        html, pic, pdf = msg.get_payload()
        self.assertIn("cid:pic1@x", glintmail.part_text(html))
        # the body shows it, though it is marked as a file and over the size for files: it came with the mail
        self.assertEqual(pic.get_payload(decode=True), base64.b64decode("iVBORw0KGgo="))
        self.assertIsNone(pic["X-Glintmail-Part"])
        self.assertEqual(pdf.get_all("X-Glintmail-Part"), ["3"])      # ours only, not the sender's
        self.assertEqual(pdf["X-Glintmail-Size"], str(int(400000 * 57 / 78)))
        self.assertEqual(glintmail.fname(pdf), "big.pdf")
        self.assertFalse(pdf.get_payload().strip())
        asked = " ".join(c[3] for c in m.fetches())
        self.assertIn("BODY.PEEK[2]", asked)
        self.assertNotIn("BODY.PEEK[3]", asked)

    def test_picture_the_body_does_not_show_stays_out(self):
        parts = dict(BIG_PARTS, **{"1": b"<p>No picture here.</p>"})
        m = BigMailServer(parts=parts)
        html, pic, pdf = glintmail.to_msg(glintmail.fetch_light(m, "INBOX", 7)).get_payload()
        self.assertEqual(pic["X-Glintmail-Part"], "2")
        self.assertNotIn("BODY.PEEK[2]", " ".join(c[3] for c in m.fetches()))

    def test_structure_that_cannot_be_read_falls_back_to_the_whole_mail(self):
        # a part with too few fields
        self.assertIsNone(glintmail.fetch_light(BigMailServer(structure=b'(("TEXT") "MIXED")'), "INBOX", 7))
        # no boundary to build it with
        parts = dict(BIG_PARTS, HEADER=b"From: a@b.c\r\nContent-Type: multipart/mixed\r\n\r\n")
        self.assertIsNone(glintmail.fetch_light(BigMailServer(parts=parts), "INBOX", 7))
        # the server gave no header at all
        self.assertIsNone(glintmail.fetch_light(BigMailServer(parts=dict(BIG_PARTS, HEADER=b"")), "INBOX", 7))

        class Odd(BigMailServer):
            def uid(self, cmd, *args):
                if cmd == "FETCH" and "BODYSTRUCTURE" in args[1]:
                    return "OK", [b"1 (UID 7 BODYSTRUCTURE (((NIL NIL) NIL) 5))"]
                return super().uid(cmd, *args)
        self.assertIsNone(glintmail.fetch_light(Odd(), "INBOX", 7))

    def test_mail_the_connection_has_not_seen_is_asked_for_again(self):
        m = BigMailServer(blind=1)
        self.assertEqual(glintmail.fetch_raw(m, "INBOX", 7), b"whole")
        self.assertEqual((m.noops, len(m.fetches())), (1, 2))
        m = BigMailServer(blind=1)
        self.assertEqual(glintmail.fetch_one(m, 7, "(UID BODYSTRUCTURE)")[b"UID"], b"7")
        self.assertEqual(m.noops, 1)
        m = BigMailServer(blind=1)
        self.assertTrue(glintmail.fetch_light(m, "INBOX", 7))
        m = BigMailServer()
        self.assertEqual(glintmail.fetch_raw(m, "INBOX", 7), b"whole")
        self.assertEqual(m.noops, 0)                                # the usual case costs nothing more

    def test_mail_that_is_gone_is_still_refused(self):
        m = BigMailServer()
        with self.assertRaises(SystemExit):
            glintmail.fetch_raw(m, "INBOX", 8)
        self.assertEqual((m.noops, len(m.fetches())), (1, 2))       # asked once more, not for ever

    def test_one_part_is_fetched_with_its_headers(self):
        m = BigMailServer()
        raw = glintmail.fetch_part_raw(m, "INBOX", 7, "3")
        self.assertNotIn(b"X-Glintmail", raw)
        p = glintmail.fetch_part(m, "INBOX", 7, "3")
        self.assertEqual((glintmail.fname(p), glintmail.part_bytes(p)), ("big.pdf", b"%PDF-1.4"))

    def test_part_number_must_be_a_part_number(self):
        for bad in ("1] BODY[", "", "1.", ".1", "1 2", "HEADER", "1\r\nA1 DELETE x", None, "1.a"):
            m = BigMailServer()
            with self.assertRaises(SystemExit, msg=repr(bad)):
                glintmail.fetch_part_raw(m, "INBOX", 7, bad)
            self.assertEqual(m.calls, [], repr(bad))                # nothing reached the server
        for good in ("1", "2.1", "10.2.3"):
            self.assertTrue(glintmail.SECTION_RE.fullmatch(good))

    def test_part_file_is_kept_beside_the_light_mail(self):
        light, part = glintmail.light_path("INBOX", 1, 7), glintmail.part_path("INBOX", 1, 7, "2.1")
        self.assertEqual(os.path.dirname(light), os.path.dirname(part))
        self.assertTrue(os.path.basename(part).startswith(os.path.basename(light)[:-len(".light.eml")] + ".part"))
        self.assertNotEqual(part, glintmail.part_path("INBOX", 1, 7, "2"))


class HeldFlags(unittest.TestCase):
    """A sync asks the server for flags; a mark the app made a moment ago may not be there yet."""

    class Server(FakeIMAP):
        def uid(self, cmd, *args):
            self.calls.append(("uid", cmd) + args)
            if cmd == "SEARCH":
                return "OK", [b"1 2"]
            return "OK", [b"1 (UID 1 FLAGS ())", b"2 (UID 2 FLAGS (\\Flagged))"]

    def setUp(self):
        self.old_dir = glintmail.CFG.d["data_dir"]
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        self.c = glintmail.db()
        for uid in (1, 2):
            self.c.execute(
                "insert into msgs(folder,uidv,uid,msgid,irt,refs,ts,frm,to_,cc,subject,atts,body,seen,flagged,"
                "answered,has_body) values('INBOX',1,?,?,'','',1700000000,'a@b.c','me@example.com','','s','','',1,0,0,1)",
                (uid, "<%d@x>" % uid))
        self.c.commit()

    def tearDown(self):
        self.c.close()
        shutil.rmtree(glintmail.CFG.d["data_dir"], ignore_errors=True)
        glintmail.CFG.d["data_dir"] = self.old_dir

    def flags(self):
        return [tuple(r) for r in self.c.execute("select seen, flagged from msgs order by uid")]

    def test_server_flags_win_when_nothing_is_held(self):
        glintmail.sync_headers(self.Server(["INBOX"]), self.c, "INBOX")
        self.assertEqual(self.flags(), [(0, 0), (0, 1)])

    def test_mark_on_its_way_is_not_undone(self):
        asked = []

        def held(folder, since):
            asked.append((folder, since))
            return {1: {"seen": 1}, 2: {"flagged": 0}}
        glintmail.sync_headers(self.Server(["INBOX"]), self.c, "INBOX", held=held)
        self.assertEqual(self.flags(), [(1, 0), (0, 0)])            # the rest still follows the server
        self.assertEqual(asked[0][0], "INBOX")
        self.assertLessEqual(asked[0][1], time.time())


if __name__ == "__main__":
    unittest.main()


class AppBridge(unittest.TestCase):
    """The glintmail command made from the app, hand-offs to the app, send later, the index version."""

    def setUp(self):
        self.old = glintmail.CFG.d["data_dir"]
        glintmail.CFG.d["data_dir"] = tempfile.mkdtemp()
        self.home = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(glintmail.CFG.d["data_dir"], ignore_errors=True)
        shutil.rmtree(self.home, ignore_errors=True)
        glintmail.CFG.d["data_dir"] = self.old

    @unittest.skipIf(sys.platform == "win32", "the launcher and PATH are a POSIX shell's here")
    def test_install_cli_makes_launcher_and_path_once(self):
        r = glintmail.install_cli(self.home)
        self.assertTrue(r["made"])
        path = os.path.join(self.home, ".local", "bin", "glintmail")
        self.assertEqual(r["path"], path)
        self.assertTrue(os.access(path, os.X_OK))
        out = subprocess.run([path, "--version"], capture_output=True, text=True, env=dict(os.environ, HOME=self.home, USERPROFILE=self.home))
        self.assertIn(glintmail.__version__, out.stdout)
        self.assertTrue(r["path_added"])
        with open(r["path_added"], encoding="utf-8") as f:
            self.assertEqual(f.read().count(".local/bin"), 1)
        again = glintmail.install_cli(self.home)
        self.assertFalse(again["made"])
        self.assertIsNone(again["path_added"])          # already on the PATH: the profile is not touched twice

    @unittest.skipIf(sys.platform == "win32", "POSIX launcher")
    def test_install_cli_keeps_a_launcher_it_did_not_make(self):
        d = os.path.join(self.home, ".local", "bin")
        os.makedirs(d)
        with open(os.path.join(d, "glintmail"), "w") as f:
            f.write("#!/bin/sh\nexec python3 -I /my/clone/glintmail.py \"$@\"\n")
        r = glintmail.install_cli(self.home)
        self.assertTrue(r["kept"])
        self.assertFalse(r["made"])
        with open(os.path.join(d, "glintmail")) as f:
            self.assertIn("/my/clone/", f.read())

    def test_asks_are_read_once_and_old_ones_dropped(self):
        glintmail.tell_app("open", "inbox:5", "Hello")
        glintmail.tell_app("draft", "drafts:7", "Re: Hello")
        got = glintmail.take_asks()
        self.assertEqual([(x["kind"], x["id"]) for x in got], [("open", "inbox:5"), ("draft", "drafts:7")])
        self.assertEqual(glintmail.take_asks(), [])
        glintmail.tell_app("open", "inbox:6")
        self.assertEqual(glintmail.take_asks(max_age=-1), [])

    def test_parse_when(self):
        now = glintmail.dt.datetime(2026, 11, 21, 10, 0, tzinfo=glintmail.CFG.tz)
        self.assertEqual(glintmail.parse_when("+2h", now), now + glintmail.dt.timedelta(hours=2))
        self.assertEqual(glintmail.parse_when("09:00", now).day, 22)        # 9:00 has passed: tomorrow
        self.assertEqual(glintmail.parse_when("11:30", now).day, 21)
        self.assertEqual(glintmail.parse_when("2026-12-01 08:15", now).hour, 8)
        with self.assertRaises(ValueError):
            glintmail.parse_when("tomorrow", now)

    def run_cli(self, *argv):
        """Run one command here as the shell would: (exit code, stdout, stderr)."""
        out, err, code = io.StringIO(), io.StringIO(), 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                a = glintmail.parser().parse_args(list(argv))
                a.fn(a)
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
                if isinstance(e.code, str):
                    print(e.code, file=sys.stderr)
            except LookupError as e:
                code = 1
                print(e, file=sys.stderr)
        return code, out.getvalue(), err.getvalue()

    def test_schedule_needs_yes_and_a_draft(self):
        code, out, err = self.run_cli("schedule", "inbox:5", "--at", "+1h", "--yes")
        self.assertNotEqual(code, 0)
        code, out, err = self.run_cli("schedule", "drafts:9", "--at", "+1h")
        self.assertIn("--yes", err)
        self.assertEqual(glintmail.sched_read(), [])
        code, out, err = self.run_cli("schedule", "drafts:9", "--at", "+1h", "--yes")
        self.assertEqual(code, 0, err)
        self.assertEqual([x["id"] for x in glintmail.sched_read()], ["drafts:9"])
        self.assertGreater(glintmail.sched_read()[0]["at"], time.time() + 3000)
        code, out, err = self.run_cli("schedule", "--list", "--json")
        self.assertEqual(json.loads(out)[0]["id"], "drafts:9")
        code, out, err = self.run_cli("schedule", "drafts:9", "--cancel")
        self.assertEqual(code, 0, err)
        self.assertEqual(glintmail.sched_read(), [])

    def test_index_from_a_newer_version_is_refused(self):
        c = glintmail.db()
        self.assertEqual(c.execute("select v from meta where k='schema'").fetchone()[0], str(glintmail.SCHEMA_VERSION))
        c.execute("insert or replace into meta values('schema', ?)", (str(glintmail.SCHEMA_VERSION + 1),))
        c.commit()
        c.close()
        with self.assertRaises(glintmail.IndexTooNew):
            glintmail.db()
        code, out, err = self.run_cli("status")
        self.assertNotEqual(code, 0)
        self.assertIn("newer Glintmail", err)


@unittest.skipIf(sys.platform == "win32", "Windows reads the registry, never the login shell")
class PasswordFromShell(unittest.TestCase):
    """An app opened from the Dock does not get the variables the shell profile exports."""

    def setUp(self):
        self.saved = (glintmail.FROZEN, glintmail.keychain_get, glintmail.subprocess.run, dict(glintmail._SHELL_ENV),
                      glintmail.CFG.d.get("password_env"))
        glintmail.CFG.d["password_env"] = "GLINTMAIL_TEST_PW_X"
        os.environ.pop("GLINTMAIL_TEST_PW_X", None)
        glintmail._SHELL_ENV.clear()
        glintmail.keychain_get = lambda *a, **k: None
        self.calls = []

        def run(argv, **kw):
            self.calls.append(argv)
            out = "" if argv[0] == "launchctl" else "s3cret\n"
            return subprocess.CompletedProcess(argv, 0, stdout=out)
        glintmail.subprocess.run = run

    def tearDown(self):
        glintmail.FROZEN, glintmail.keychain_get, glintmail.subprocess.run, old, glintmail.CFG.d["password_env"] = self.saved
        glintmail._SHELL_ENV.clear()
        glintmail._SHELL_ENV.update(old)

    def test_the_app_asks_the_login_shell_once(self):
        glintmail.FROZEN = True
        self.assertEqual(glintmail.find_password(), "s3cret")
        self.assertEqual(glintmail.find_password(), "s3cret")
        shells = [c for c in self.calls if c[0] != "launchctl"]
        self.assertEqual(len(shells), 1)                         # asked once, then remembered
        self.assertEqual(shells[0][-1], "printenv GLINTMAIL_TEST_PW_X")

    def test_a_terminal_does_not_ask_the_shell(self):
        glintmail.FROZEN = False
        self.assertIsNone(glintmail.find_password())
        self.assertEqual(self.calls, [])

    def test_odd_variable_names_are_never_put_in_a_command(self):
        self.assertIsNone(glintmail.shell_env("X; rm -rf ~"))
        self.assertEqual(self.calls, [])


class PasswordOrder(unittest.TestCase):
    """The keychain comes first, so a password saved in Settings counts at once (#174); the variable is the
    fallback; Ragdoll Mail's saved password and RAGDOLL_PASSWORD still count."""

    def setUp(self):
        self.saved = (glintmail.keychain_get, dict(glintmail.CFG.d), glintmail.FROZEN)
        glintmail.CFG.d.update(user="me@example.com", password_env="GLINTMAIL_PASSWORD")
        glintmail.FROZEN = False
        self.keys = {}
        glintmail.keychain_get = lambda acct, service=glintmail.KEYCHAIN_SERVICE: self.keys.get((service, acct))
        for n in ("GLINTMAIL_PASSWORD", "RAGDOLL_PASSWORD", "MY_PW"):
            self.addCleanup(os.environ.pop, n, None)
            os.environ.pop(n, None)

    def tearDown(self):
        glintmail.keychain_get, d, glintmail.FROZEN = self.saved
        glintmail.CFG.d.clear()
        glintmail.CFG.d.update(d)

    def test_keychain_beats_the_variable(self):
        os.environ["GLINTMAIL_PASSWORD"] = "from-env"
        self.keys[("glintmail", "me@example.com")] = "from-keychain"
        self.assertEqual(glintmail.find_password(), "from-keychain")

    def test_variable_when_nothing_is_saved(self):
        os.environ["GLINTMAIL_PASSWORD"] = "from-env"
        self.assertEqual(glintmail.find_password(), "from-env")

    def test_ragdoll_mail_password_and_variable(self):
        self.keys[("ragdoll-mail", "me@example.com")] = "old-keychain"
        self.assertEqual(glintmail.find_password(), "old-keychain")
        self.keys.clear()
        os.environ["RAGDOLL_PASSWORD"] = "old-env"
        self.assertEqual(glintmail.find_password(), "old-env")

    def test_a_named_variable_has_no_legacy_fallback(self):
        glintmail.CFG.d["password_env"] = "MY_PW"
        os.environ["RAGDOLL_PASSWORD"] = "old-env"
        self.assertIsNone(glintmail.find_password())


class RagdollShim(unittest.TestCase):
    """ragdoll.py: Ragdoll Mail's command, kept for copies made before the new name (their update reads it)."""

    def test_same_version_and_it_runs(self):
        root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
        with open(os.path.join(root, "ragdoll.py"), encoding="utf-8") as f:
            m = re.search(r'^__version__ = "([^"]+)"', f.read(), re.M)
        self.assertEqual(m.group(1), glintmail.__version__)
        r = subprocess.run([sys.executable, "-I", "-B", "ragdoll.py", "--version"], cwd=root, capture_output=True,
                           text=True, env=dict(os.environ, GLINTMAIL_NO_UPDATE_CHECK="1"), timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(glintmail.__version__, r.stdout)


class RagdollMailFolders(unittest.TestCase):
    """Ragdoll Mail's settings and index are used where they are; a Glintmail folder wins once it exists."""

    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, True)
        self.env = {k: os.environ.get(k) for k in ("HOME", "GLINTMAIL_CONFIG", "RAGDOLL_CONFIG", "USERPROFILE")}
        os.environ["HOME"] = os.environ["USERPROFILE"] = self.home
        os.environ.pop("GLINTMAIL_CONFIG", None)
        os.environ.pop("RAGDOLL_CONFIG", None)

    def tearDown(self):
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def test_old_folders_are_used_until_new_ones_exist(self):
        old = os.path.join(self.home, ".config", "ragdoll-mail")
        os.makedirs(old)
        with open(os.path.join(old, "config.json"), "w") as f:
            f.write('{"user": "Me@Example.com"}')
        os.makedirs(os.path.join(self.home, ".local", "share", "ragdoll-mail"))
        self.assertEqual(glintmail.config_path(), os.path.join(old, "config.json"))
        c = glintmail.load_config()
        self.assertEqual(c.user, "me@example.com")
        self.assertEqual(os.path.normpath(c.home), os.path.join(self.home, ".local", "share", "ragdoll-mail"))
        os.makedirs(os.path.join(self.home, ".config", "glintmail"))
        with open(os.path.join(self.home, ".config", "glintmail", "config.json"), "w") as f:
            f.write("{}")
        self.assertEqual(glintmail.config_path(), os.path.join(self.home, ".config", "glintmail", "config.json"))

    def test_a_new_computer_gets_glintmail_folders(self):
        self.assertEqual(glintmail.config_path(), os.path.join(self.home, ".config", "glintmail", "config.json"))
        self.assertEqual(os.path.normpath(glintmail.load_config().home), os.path.join(self.home, ".local", "share", "glintmail"))

    def test_ragdoll_variables_still_work(self):
        os.environ["RAGDOLL_CONFIG"] = "/x/config.json"
        self.addCleanup(os.environ.pop, "RAGDOLL_CONFIG", None)
        self.assertEqual(glintmail.config_path(), "/x/config.json")


class ServersFromMx(unittest.TestCase):
    """A company address (name@company.com) finds its mail service from the domain's MX records."""
    MAC = ("Server:\t\t192.168.1.1\nAddress:\t192.168.1.1#53\n\nNon-authoritative answer:\n"
           "example.com\tmail exchanger = 10 mxbiz2.qq.com.\nexample.com\tmail exchanger = 5 mxbiz1.qq.com.\n")
    WIN = ("Server:  router\nAddress:  192.168.1.1\n\nNon-authoritative answer:\n"
           "example.com\tMX preference = 10, mail exchanger = mx2.zoho.eu\n"
           "example.com\tMX preference = 5, mail exchanger = mx.zoho.eu\n")

    def setUp(self):
        self.saved = glintmail.subprocess.run
        self.out, self.calls = "", []

        def run(argv, **kw):
            self.calls.append(argv)
            return subprocess.CompletedProcess(argv, 0, self.out, "")
        glintmail.subprocess.run = run
        self.addCleanup(setattr, glintmail.subprocess, "run", self.saved)

    def test_mac_output_best_first(self):
        self.out = self.MAC
        self.assertEqual(glintmail.mx_hosts("example.com"), ["mxbiz1.qq.com", "mxbiz2.qq.com"])
        self.assertEqual(glintmail.servers_from_mx("example.com"),
                         {"imap_host": "imap.exmail.qq.com", "smtp_host": "smtp.exmail.qq.com", "smtp_port": 465})

    def test_windows_output_and_regional_hosts(self):
        self.out = self.WIN
        self.assertEqual(glintmail.servers_from_mx("example.com")["imap_host"], "imap.zoho.eu")

    def test_unknown_service_and_odd_domains(self):
        self.out = "example.com\tmail exchanger = 10 mail.example.com.\n"
        self.assertIsNone(glintmail.servers_from_mx("example.com"))
        self.assertEqual(glintmail.mx_hosts("x; rm -rf ~"), [])
        self.assertEqual(glintmail.mx_hosts("-type=any"), [])
        self.assertEqual(len(self.calls), 1)

    def test_no_nslookup(self):
        def missing(*a, **k):
            raise FileNotFoundError("nslookup")
        glintmail.subprocess.run = missing
        self.assertIsNone(glintmail.servers_from_mx("example.com"))


class SmtpPorts(unittest.TestCase):
    def test_587_must_switch_to_tls(self):
        made = []

        class Plain:
            def __init__(self, host, port, timeout):
                made.append((host, port))

            def starttls(self, context):
                raise glintmail.smtplib.SMTPNotSupportedError("STARTTLS extension not supported by server.")

            def close(self):
                made.append("closed")
        saved = glintmail.smtplib.SMTP
        glintmail.smtplib.SMTP = Plain
        try:
            with self.assertRaises(glintmail.smtplib.SMTPNotSupportedError):
                glintmail.smtp_open("smtp.example.com", 587, 5)
        finally:
            glintmail.smtplib.SMTP = saved
        self.assertEqual(made, [("smtp.example.com", 587), "closed"])


class Setup(unittest.TestCase):
    """glintmail setup: signs in to both servers, then saves the settings and the password."""

    class Imap:
        def __init__(self, *a, **k):
            self.user = None

        def login(self, user, pw):
            if pw != "right":
                raise glintmail.imaplib.IMAP4.error("LOGIN failed")

        def list(self):
            return "OK", [rb'(\HasNoChildren) "/" "INBOX"', rb'(\HasNoChildren \Sent) "/" "Sent Messages"',
                          rb'(\HasNoChildren \Drafts) "/" "Drafts"', rb'(\HasNoChildren \Junk) "/" "Junk"']

        def logout(self):
            pass

    class Smtp:
        def login(self, user, pw):
            pass

        def quit(self):
            pass

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cfg = os.path.join(self.tmp, "config.json")
        self.saved = {}
        for target, value in (("config_path", lambda path=None: self.cfg),
                              ("smtp_open", lambda *a, **k: self.Smtp()),
                              ("keychain_set", lambda user, pw: self.saved.update({user: pw})),
                              ("servers_from_mx", lambda dom: {"imap_host": "imap.exmail.qq.com",
                                                               "smtp_host": "smtp.exmail.qq.com", "smtp_port": 465})):
            p = mock.patch.object(glintmail, target, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(glintmail.imaplib, "IMAP4_SSL", self.Imap)
        p.start()
        self.addCleanup(p.stop)

    def run_setup(self, *argv, password="right"):
        out = io.StringIO()
        with mock.patch.object(glintmail.sys, "stdin", io.StringIO(password + "\n")), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            glintmail.cmd_setup(glintmail.parser().parse_args(["setup", "--password-stdin", *argv]))
        return out.getvalue()

    def test_finds_servers_and_folders_and_saves(self):
        out = self.run_setup("--user", "Me@Huaming.com", "--name", "Me")
        with open(self.cfg, encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertEqual((cfg["user"], cfg["name"], cfg["imap"], cfg["smtp"]),
                         ("me@huaming.com", "Me", {"host": "imap.exmail.qq.com", "port": 993},
                          {"host": "smtp.exmail.qq.com", "port": 465}))
        self.assertEqual((cfg["folders"]["sent"], cfg["folders"]["junk"]), ("Sent Messages", "Junk"))
        self.assertEqual(self.saved, {"me@huaming.com": "right"})
        self.assertIn("glintmail sync", out)

    def test_known_provider_and_own_servers(self):
        self.run_setup("--user", "a@gmail.com", "--name", "")
        with open(self.cfg, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["imap"]["host"], "imap.gmail.com")
        self.run_setup("--user", "a@x.com", "--name", "", "--imap", "mail.x.com:143", "--smtp", "mail.x.com:587")
        with open(self.cfg, encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertEqual((cfg["imap"], cfg["smtp"]), ({"host": "mail.x.com", "port": 143}, {"host": "mail.x.com", "port": 587}))

    def test_wrong_password_saves_nothing(self):
        with self.assertRaises(SystemExit) as e:
            self.run_setup("--user", "a@gmail.com", "--name", "", password="wrong")
        self.assertIn("app password", str(e.exception))
        self.assertFalse(os.path.exists(self.cfg))
        self.assertEqual(self.saved, {})

    def test_keeps_other_settings_and_refuses_a_broken_file(self):
        with open(self.cfg, "w", encoding="utf-8") as f:
            json.dump({"signature": "~/sig.html", "lang": "en"}, f)
        self.run_setup("--user", "a@gmail.com", "--name", "")
        with open(self.cfg, encoding="utf-8") as f:
            cfg = json.load(f)
        self.assertEqual((cfg["signature"], cfg["lang"], cfg["user"]), ("~/sig.html", "en", "a@gmail.com"))
        with open(self.cfg, "w", encoding="utf-8") as f:
            f.write("{broken")
        with self.assertRaises(SystemExit):
            self.run_setup("--user", "a@gmail.com", "--name", "")

    def test_no_keyring_says_which_variable(self):
        def none(user, pw):
            raise OSError("no keychain on this system")
        err = io.StringIO()
        with mock.patch.object(glintmail, "keychain_set", none), contextlib.redirect_stderr(err), \
                mock.patch.object(glintmail.sys, "stdin", io.StringIO("right\n")), contextlib.redirect_stdout(io.StringIO()):
            glintmail.cmd_setup(glintmail.parser().parse_args(["setup", "--password-stdin", "--user", "a@gmail.com", "--name", ""]))
        self.assertIn("export GLINTMAIL_PASSWORD=", err.getvalue())
        with open(self.cfg, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["password_env"], "GLINTMAIL_PASSWORD")
