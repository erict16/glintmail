"""Offline tests: a draft's files sit under the subject, as in a received mail, and fold when there are many (#166)."""
import os, re, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail_app as A  # noqa: E402

APP = os.path.join(os.path.dirname(A.__file__), "app")


def read(name):
    with open(os.path.join(APP, name), encoding="utf-8") as f:
        return f.read()


class ComposeAtts(unittest.TestCase):
    def test_files_under_the_subject(self):
        js = read("app.js")
        body = js[js.index("function renderCompose() {"):js.index("function sigBox(c) {")]
        with open(os.path.join(os.path.dirname(APP), "frontend", "src", "Compose.svelte"), encoding="utf-8") as f:
            svelte = f.read()
        # the files' row comes right after the subject, before the formatting bar and the text
        self.assertLess(svelte.index('class="subject-input"'), svelte.index('id="compose-atts"'))
        self.assertLess(svelte.index('id="compose-atts"'), svelte.index('class="editor"'))
        self.assertIn("atts.after(fmtBar());", body)
        self.assertEqual(svelte.count('id="compose-atts"'), 1)        # no second row at the bottom any more

    def test_many_files_fold_in_compose_too(self):
        js, css = read("app.js"), read("style.css")
        self.assertEqual(len(re.findall(r"= attsFold\(atts, ", js)), 2)    # reading pane and compose share one fold
        render = js[js.index("function renderAtts() {"):js.index("function pickFiles() {")]
        self.assertIn("c.attsOpen = open", render)
        self.assertIn('el("div", { class: "atts-foot" }, more)', render)
        self.assertIn("if (files.length) c.attsOpen = true;", js)          # files just added stay in sight
        self.assertIn(".compose-atts .atts { margin: 2px 0 12px; }", css)
        self.assertNotIn(".compose .atts { margin-top: 18px; }", css)


if __name__ == "__main__":
    unittest.main()
