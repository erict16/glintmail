"""Offline tests for the sideways scrollbar of a mail wider than the reader: the app's thin bar, not Windows'
thick grey one with arrows, with room above and below it."""
import json, os, re, shutil, subprocess, unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
NODE = shutil.which("node")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def theme_vars():
    """{"light": {...}, "dark": {...}}: the colour variables of app/style.css."""
    css = re.sub(r"/\*.*?\*/", "", read("app", "style.css"), flags=re.S)
    out = {}
    for name, sel in (("light", r":root\s*\{"), ("dark", r':root\[data-theme="dark"\]\s*\{')):
        body = css[re.search(sel, css).end():]
        body = body[:body.index("}")]
        out[name] = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", body))
    return out


def bar_source():
    src = read("app", "app.js")
    m = re.search(r"const frameBarCss = .*?`html\.rd-x body\{padding-bottom:8px\}`;", src, flags=re.S)
    assert m, "frameBarCss not found in app/app.js"
    return m.group(0)


class FrameBar(unittest.TestCase):
    def test_the_frame_gets_the_bar_style(self):
        """The mail is drawn in its own document: style.css does not reach it, so frameCss must carry the bar."""
        src = read("app", "app.js")
        body = src[src.index("function frameCss("):src.index("const hitCss")]
        self.assertIn("${frameBarCss(dark)}", body)

    def test_no_standard_scrollbar_properties(self):
        """Chromium (WebView2) drops every ::-webkit-scrollbar rule once scrollbar-width or scrollbar-color is set."""
        for text in (bar_source(), read("app", "style.css")):
            self.assertNotIn("scrollbar-width", text)
            self.assertNotIn("scrollbar-color", text)

    def test_windows_keeps_the_app_scrollbars_shown(self):
        """On Windows a bar that shows only while its box scrolls read as no bar at all (the reader looked
        endless): there the thumb stays drawn, darker under the pointer, and the Mac keeps its own way."""
        css = re.sub(r"/\*.*?\*/", "", read("app", "style.css"), flags=re.S)
        self.assertRegex(css, r"\.win ::-webkit-scrollbar-thumb\s*\{\s*background-color:\s*var\(--line-2\)")
        self.assertRegex(css, r"\.win ::-webkit-scrollbar-thumb:hover[^{]*\{\s*background-color:\s*var\(--text-3\)")
        self.assertRegex(css, r"(?m)^::-webkit-scrollbar-thumb\s*\{[^}]*background:\s*transparent")
        self.assertIn('classList.add(MAC ? "mac" : WIN ? "win" : "other")', read("app", "app.js"))

    def test_wide_class_set_where_the_frame_is_fitted(self):
        src = read("app", "app.js")
        fit = src[src.index("const fit = () => {"):src.index("st.fit = fit;")]
        self.assertIn('classList.toggle("rd-x", wide)', fit)
        self.assertIn('frame.classList.toggle("wide-x", wide)', fit)
        self.assertIn("scrollWidth > d.documentElement.clientWidth + 1", fit)

    def test_room_between_the_bar_and_the_dots(self):
        css = re.sub(r"/\*.*?\*/", "", read("app", "style.css"), flags=re.S)
        rule = re.search(r"\.frame\.wide-x \+ \.quote-toggle\s*\{([^}]*)\}", css)
        self.assertIsNotNone(rule)
        self.assertIn("margin-top: 8px", rule.group(1))
        # a mail that is not wide keeps the old 6px
        self.assertRegex(css, r"\.quote-toggle \{ margin: 6px 0 0;")


@unittest.skipUnless(NODE, "node is not installed")
class FrameBarCss(unittest.TestCase):
    def css(self, dark):
        out = subprocess.run([NODE, "-e", bar_source() + "\nconsole.log(JSON.stringify(frameBarCss(%s)));" % json.dumps(dark)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def rules(self, dark):
        return dict((s.strip(), b) for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", self.css(dark)))

    def test_thin_bar_without_arrows(self):
        for dark in (False, True):
            r = self.rules(dark)
            self.assertIn("height:10px", r["::-webkit-scrollbar"])           # as the app's own: 10px with a 2px edge
            self.assertIn("display:none", r["::-webkit-scrollbar-button"])
            self.assertIn("background:transparent", r["::-webkit-scrollbar-track,::-webkit-scrollbar-corner"])
            thumb = r["::-webkit-scrollbar-thumb"]
            for part in ("border-radius:10px", "border:2px solid transparent", "background-clip:padding-box"):
                self.assertIn(part, thumb)

    def test_colours_follow_the_theme(self):
        """The same colours as the app's bars: --line-2, and --text-3 under the pointer."""
        v = theme_vars()
        for dark, name in ((False, "light"), (True, "dark")):
            r = self.rules(dark)
            self.assertIn("background-color:" + v[name]["--line-2"], r["::-webkit-scrollbar-thumb"])
            self.assertIn("background-color:" + v[name]["--text-3"],
                          r["::-webkit-scrollbar-thumb:hover,::-webkit-scrollbar-thumb:active"])

    def test_room_above_the_bar_only_for_a_wide_mail(self):
        r = self.rules(False)
        self.assertEqual(r["html.rd-x body"], "padding-bottom:8px")
        self.assertFalse([s for s, b in r.items() if "padding-bottom" in b and "rd-x" not in s])


if __name__ == "__main__":
    unittest.main()
