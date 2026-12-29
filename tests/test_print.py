"""Offline tests for printing a mail and saving it as a PDF (#119)."""
import json, os, re, shutil, subprocess, unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
NODE = shutil.which("node")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


@unittest.skipUnless(NODE, "node is not installed")
class PrintDocument(unittest.TestCase):
    """The page built for the print dialog: the pure part of app/app.js, run in node."""

    def js(self, code):
        src = read("app", "app.js")
        start, end = src.index("// ---- print pure: start"), src.index("// ---- print pure: end")
        out = subprocess.run([NODE, "-e", src[start:end] + "\nconsole.log(JSON.stringify((() => {" + code + "})()));"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    L = ('{ no_subject: "(no subject)", from: "From", to: "To", cc: "Cc", bcc: "Bcc", date: "Date", '
         'atts: "Attachments" }')

    def test_head_has_every_line_escaped(self):
        h = self.js("return printHead({ subject: 'Quote <b>&</b> PO', from: { name: 'Jane \"J\" Doe', addr: 'jane@x.com' },"
                    " to: [{ name: '', addr: 'a@x.com' }, { name: 'Bo', addr: 'bo@x.com' }], cc: [], bcc: [],"
                    " atts: [{ name: 'quote.pdf' }, { name: 'a<b>.xlsx' }] }, " + self.L + ", 'Tue, 1 Dec 2026, 13:37');")
        self.assertIn("<h1 dir=\"auto\">Quote &lt;b&gt;&amp;&lt;/b&gt; PO</h1>", h)
        self.assertIn("<th>From</th><td dir=\"auto\">Jane &quot;J&quot; Doe &lt;jane@x.com&gt;</td>", h)
        self.assertIn("<th>To</th><td dir=\"auto\">a@x.com, Bo &lt;bo@x.com&gt;</td>", h)
        self.assertIn("<th>Date</th><td dir=\"auto\">Tue, 1 Dec 2026, 13:37</td>", h)
        self.assertIn("<th>Attachments</th><td dir=\"auto\">quote.pdf, a&lt;b&gt;.xlsx</td>", h)
        self.assertNotIn("<th>Cc</th>", h)                 # an empty line is left out
        self.assertNotIn("<th>Bcc</th>", h)
        self.assertNotIn("<b>", h)

    def test_head_without_subject_or_files(self):
        h = self.js("return printHead({ subject: '', from: { name: '', addr: 'a@x.com' }, to: [], cc: [{ name: 'C', addr: 'c@x.com' }],"
                    " atts: [] }, " + self.L + ", '');")
        self.assertIn("<h1 dir=\"auto\">(no subject)</h1>", h)
        self.assertIn("<th>Cc</th>", h)
        for k in ("To", "Date", "Attachments"):
            self.assertNotIn("<th>%s</th>" % k, h)

    def test_doc_keeps_the_mail_scripts_off_and_web_pictures_as_the_reader_had_them(self):
        d = self.js("return [false, true].map((remote) => printDoc({ head: '<header></header>', body: '<p>hi</p>', css: 'p{}',"
                    " remote, title: 'A <title>' }));")
        for doc, remote in zip(d, (False, True)):
            csp = re.search(r'Content-Security-Policy" content="([^"]+)"', doc).group(1)
            self.assertIn("script-src 'none'", csp)
            self.assertIn("default-src 'none'", csp)
            self.assertEqual("https:" in csp, remote)
            self.assertIn("<title>A &lt;title&gt;</title>", doc)
            self.assertIn('<div class="pr"><header></header><div class="pr-body"><p>hi</p></div></div>', doc)

    def test_paper_is_light_with_margins_footer_and_no_cut_rows(self):
        css = self.js("return printCss('sans-serif', 'Quote \"PO\" </style><script>');")
        self.assertIn("color-scheme:light", css)
        self.assertIn("background:#fff", css)
        self.assertNotIn("invert", css)
        self.assertIn("font:11pt/1.5 sans-serif", css)
        self.assertIn("margin:16mm 16mm 18mm", css)
        self.assertIn('counter(page) " / " counter(pages)', css)
        self.assertIn("@top-center{content:\"\"}", css)     # Chromium's own header (time, window name) stays off
        self.assertNotIn("</style>", css)                  # the subject never ends the style sheet
        self.assertIn('content:"Quote \\"PO\\" \\3c /style>\\3c script>"', css)
        self.assertRegex(css, r"\.pr-head\{[^}]*break-inside:avoid")
        self.assertRegex(css, r"\.pr-body img,\.pr-body tr,\.pr-body li\{break-inside:avoid")
        self.assertIn(".pr-body img{max-width:100%!important}", css)

    def test_css_string(self):
        self.assertEqual(self.js(r"return cssStr('a\\b\"c\nd<e');"), '"a\\\\b\\"c d\\3c e"')
        self.assertEqual(self.js("return cssStr(null);"), '""')

    def test_fit_scale(self):
        self.assertEqual(self.js("return [fitScale(600), fitScale(673), fitScale(1344), fitScale(5000), fitScale(1000, 500)];"),
                         [1, 1, 0.5, 0.3, 0.5])

    def test_no_web_urls(self):
        self.assertEqual(self.js("return noWebUrls(\"a{background:url('https://t.example/p.gif') no-repeat}b{background:url(//x.example/a.png)}"
                                 "c{background:url( http://x/y )}d{background:url(data:image/png;base64,AA)}\");"),
                         "a{background:none no-repeat}b{background:none}c{background:none}d{background:url(data:image/png;base64,AA)}")


class PrintWiring(unittest.TestCase):
    """Where the print sits in the app: the key, the toolbar, the words, the icon, the print style sheet."""

    def test_key_and_toolbar(self):
        src = read("app", "app.js")
        on_key = src[src.index("function onKey(e)"):]
        p = on_key.index('e.key.toLowerCase() === "p"')
        self.assertLess(p, on_key.index("if (S.compose)"))  # never the whole window, also while writing
        self.assertIn("printMail()", on_key[p:p + 200])
        self.assertIn('iconBtn("printer", t("print"), printMail, { key: MOD + "P", disabled: !has })', src)
        self.assertIn("[mod + 'P', 'print']", read("frontend", "src", "Shortcuts.svelte"))
        # the Mac's WebKit prints the window's own page (pywebview's browserDelegate); Chromium a frame of its own
        self.assertIn("if (WEBKIT) await printInPage(parts); else await printInFrame(printDoc(parts));", src)
        self.assertIn('window.webkit?.messageHandlers?.browserDelegate', src)
        self.assertIn('sandbox: "allow-same-origin allow-modals"', src)

    def test_words_and_icon(self):
        i18n = read("app", "i18n.js")
        block = i18n[i18n.index("const MORE_I_PRINT"):]
        for lang in ("en", "zh-Hans", "zh-Hant", "ja", "ko", "es", "fr", "de"):
            line = re.search(r'"%s": \{([^}]*)\}' % re.escape(lang), block).group(1)
            for k in ("print:", "pr_from:", "pr_atts:"):
                self.assertIn(k, line, lang)
        self.assertRegex(read("app", "icons.js"), r'\n"printer": "<path ')

    def test_print_style_sheet(self):
        css = read("app", "style.css")
        rule = css[css.index("@media print"):]
        self.assertIn("html.printing body > :not(#print-sheet) { display: none !important; }", rule)
        self.assertIn("background: #fff !important; color-scheme: light;", rule)
        # off screen the page's copy is clipped and out of reach (a mail's own fixed boxes cannot cover the app)
        self.assertRegex(css, r"#print-sheet \{[^}]*contain: layout paint;[^}]*visibility: hidden;[^}]*pointer-events: none;")


if __name__ == "__main__":
    unittest.main()
