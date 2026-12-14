"""Offline tests for the mail list's stylesheet: the thin line between two grey rows (#30, #127)."""
import os, re, unittest

CSS = os.path.join(os.path.dirname(__file__), "..", "app", "style.css")


def rules():
    """(selector, body) for every rule in app/style.css, comments taken out."""
    with open(CSS, encoding="utf-8") as f:
        text = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
    return [(m.group(1).strip(), m.group(2)) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", text)]


class RowGap(unittest.TestCase):
    def test_grey_rows_do_not_use_the_background_shorthand(self):
        """The shorthand sets background-clip back to border-box, so the grey fills the see-through top
        border and a selected row touches the hovered one next to it."""
        bad = []
        for sel, body in rules():
            for one in sel.split(","):
                if re.search(r"\.row(\.on|\.ctx|:hover)", one) and "::" not in one and re.search(r"(^|[;\s])background\s*:", body):
                    bad.append(one.strip())
        self.assertEqual(bad, [], "use background-color on these, not background:")

    def test_the_line_is_there(self):
        row = " ".join(b for s, b in rules() if s == ".row")
        self.assertIn("border-top: 2px solid transparent", row)       # Eric, 30th Nov 2026: 2px, not 1px
        self.assertIn("padding-top: 9px", row)                          # the row stays as tall as before
        self.assertIn("background-clip: padding-box", row)

    def test_a_selection_stays_one_block(self):
        r = dict(rules())
        self.assertIn("background-clip: border-box", r.get(".row.on + .row.on", ""))
        # the pixel that closes a run hangs on the rows themselves, not on a class app.js may leave behind
        self.assertIn("box-shadow", r.get(".rows .row.on + .row.on", ""))
        for sel, body in rules():
            if "on-next" in sel:
                self.assertNotIn("box-shadow", body, sel)


def read(*p):
    with open(os.path.join(os.path.dirname(__file__), "..", *p), encoding="utf-8") as f:
        return f.read()


class ListAndCompose(unittest.TestCase):
    def test_marks_sit_on_the_letters_middle(self):
        """The unread dot and the reply arrows on the middle of the capitals, not of the small letters: hung on the
        text's baseline, whole-pixel offsets, the same on every platform (#159: no Mac-only nudge)."""
        r = {}
        for sel, body in rules():
            r[sel] = r.get(sel, "") + body
        for sel in (".row .dot", ".row .mk", ".row .meta"):
            self.assertIn("align-self: baseline", r.get(sel, ""), sel)
        self.assertIn("top: -1px", r[".row .dot"])
        self.assertIn("top: 1px", r[".row .mk"])
        self.assertIn("align-self: baseline", r.get(".row .who, .row .subj, .row .snip", ""))
        self.assertIn("line-height: 20px", r.get(".row .who", ""))
        self.assertFalse([s for s, _ in rules() if s.startswith(".mac .row")])

    def test_save_all_sits_on_the_right(self):
        """Save all to Downloads stands at the right edge under the files (Eric, 30th Nov 2026)."""
        body = dict(rules()).get(".atts-all", "")
        self.assertIn("margin: -6px 0 16px auto", body)
        self.assertIn("width: fit-content", body)

    def test_star_among_the_hover_buttons(self):
        js = read("app", "app.js")
        self.assertIn('data-act="star"', js)
        self.assertIn('if (act.dataset.act === "star") return markMail(ids, "flagged", !rowOf(id)?.flagged);', js)

    def test_first_search_opens_smoothly(self):
        """A blur in the opening animation made the GPU build a new effect on the first search; typing is set up
        once while the app is idle (warmTyping), not in the middle of that animation."""
        self.assertNotIn("blur(", " ".join(b for s, b in rules() if "search" in s))
        self.assertNotIn("filter: blur", read("app", "style.css").split("@keyframes search-words", 1)[1].split("}", 2)[0])
        js = read("app", "app.js")
        self.assertIn("warmTyping();", js)

    def test_a_click_on_a_recipient_edits_it(self):
        js = read("app", "app.js")
        self.assertIn("onclick: () => edit(k)", js)
        self.assertIn("c[key].splice(at, 0, ...fresh)", js)


if __name__ == "__main__":
    unittest.main()


class RowsLeaveSmoothly(unittest.TestCase):
    def test_a_row_gone_on_refresh_folds_away(self):
        """Mail moved or deleted elsewhere folded nowhere: its row vanished on the next refresh and the rows
        below jumped up (#207). It now folds away like a row moved here."""
        js = read("app", "app.js")
        body = js.split("function renderRows()", 1)[1].split("\nfunction ", 1)[0]
        self.assertIn("foldRows(fold)", body)
        self.assertIn("n._fold", body)                    # rows still folding are left to finish
        fold = js.split("function foldRows(", 1)[1].split("\nfunction ", 1)[0]
        self.assertIn("n._fold = true", fold)
