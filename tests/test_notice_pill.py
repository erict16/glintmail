"""Offline tests for the pills at the foot of the window and the new-mail notice (app.js toast, clock, showNews,
drawNews; style.css .toast, .notice)."""
import json, os, re, shutil, subprocess, unittest

HERE = os.path.dirname(__file__)


def read(*p):
    with open(os.path.join(HERE, "..", *p), encoding="utf-8") as f:
        return f.read()


JS = read("app", "app.js")
CSS = re.sub(r"/\*.*?\*/", "", read("app", "style.css"), flags=re.S)


def fn(name):
    s = JS[JS.index(name):]
    return s[:s.index("\n}\n") + 2]


def rule(sel):
    return " ".join(m.group(2) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", CSS) if m.group(1).strip() == sel)


class Notice(unittest.TestCase):
    def test_who_subject_and_first_line(self):
        f = fn("function drawNews(")
        for part in ('"notice-who"', '"notice-subj"', '"notice-snip"', "initials(items[0].from)"):
            self.assertIn(part, f)
        # one line each, cut with an ellipsis, never two lines that make the card jump
        both = rule(".notice-who, .notice-subj, .notice-snip, .notice-line .who, .notice-line .subj")
        self.assertIn("white-space: nowrap", both)
        self.assertIn("text-overflow: ellipsis", both)

    def test_more_mail_joins_the_one_card(self):
        s = fn("function showNews(")
        self.assertIn("concat(NEWS?.items || [])", s)
        self.assertIn("drawNews(items)", s)
        self.assertNotIn('toast(', s)
        f = fn("function drawNews(")
        self.assertIn('t("n_new_mail", items.length)', f)
        self.assertIn("items.slice(0, 3)", f)          # up to three lines; the count says the rest
        self.assertIn("NEWS.clock.again(NEWS_MS)", f)   # its time starts again
        self.assertIn("node.replaceChildren(", f)        # the same card, in the same place

    def test_quick_actions_use_the_apps_own_icons_and_words(self):
        f = fn("function drawNews(")
        self.assertIn('act("mail-open", t("read"), () => markMail(ids, "seen", true))', f)
        self.assertIn('act("archive", t("archive_it"), () => moveMail(ids, "archive"))', f)
        self.assertIn('act("x", t("close")', f)
        ICONS = read("app", "icons.js")
        for name in ("mail-open", "archive", "x"):
            self.assertRegex(ICONS, r'["\']?%s["\']?\s*:' % re.escape(name))

    def test_keyboard_and_screen_reader(self):
        f = fn("function drawNews(")
        self.assertIn('role: "article", tabindex: 0', f)
        self.assertIn('"aria-label", say', f)
        self.assertIn('"aria-live": "polite"', f)
        self.assertIn('pillKeys(node', f)
        k = fn("function pillKeys(")
        self.assertIn('e.key === "Escape"', k)
        self.assertIn("e.stopPropagation()", k)         # E, Backspace... do not act on the list from a notice
        self.assertIn('$("#rows")?.focus()', k)
        self.assertIn('role: "region", "aria-label": t("notifications")', JS)
        self.assertIn('role: opts.error ? "alert" : "status"', fn("function toast("))
        self.assertIn("outline", rule(".notice:focus-visible"))

    def test_place_clear_of_the_edges_and_the_pills(self):
        box = rule(".notices")
        self.assertIn("right: 16px", box)
        self.assertIn("bottom: 16px", box)
        self.assertIn("calc(100vw - 32px)", box)
        d = fn("function dodge(")
        self.assertIn("pills.style.bottom", d)
        self.assertIn("transition: bottom", rule(".toasts"))
        self.assertIn('addEventListener("resize"', JS[JS.index("function dodge("):][:1200])

    def test_buttons_come_up_without_moving_anything(self):
        acts = rule(".notice-acts")
        self.assertIn("position: absolute", acts)
        self.assertIn("opacity: 0", acts)
        self.assertIn("opacity: 1", rule(".notice:hover .notice-acts, .notice:focus-within .notice-acts"))

    def test_motion(self):
        self.assertIn("notice-in", rule(".notice"))
        self.assertIn("notice-out", rule(".notice.out"))
        for k in ("notice-in", "notice-out"):
            self.assertIn("@keyframes " + k, CSS)
        g = fn("function glide(")
        self.assertIn("REDUCED.matches", g)
        self.assertIn("getBoundingClientRect", g)

    def test_pill_shape(self):
        t = rule(".toast")
        self.assertIn("border-radius: 20px", t)
        self.assertIn("min-height: 40px", t)
        # the bar sits inside the rounded ends
        self.assertIn("left: 16px; right: 16px", rule(".toast-bar"))


CLOCK_RUN = r"""
const REDUCED = { matches: true };
const document = { hasFocus: () => true, hidden: false };
const performance = globalThis.performance;
%s
%s
function node() {
  const on = {};
  return { addEventListener: (k, f) => { on[k] = f; }, fire: (k, e = {}) => on[k](e), contains: () => false };
}
const out = {};
const t0 = performance.now();
const since = () => Math.round(performance.now() - t0);
// 1. alone: it ends after its time
await new Promise((ok) => { const n = node(); clock(n, 300, () => { out.plain = since(); ok(); }); });
// 2. the pointer on it holds it; after it leaves it keeps at least 1.5 s
const t1 = performance.now();
await new Promise((ok) => {
  const n = node();
  clock(n, 300, () => { out.held = Math.round(performance.now() - t1); ok(); });
  setTimeout(() => n.fire("pointerenter"), 100);
  setTimeout(() => n.fire("pointerleave"), 700);
});
// 3. focus in it holds it too; again() starts its time over
const t2 = performance.now();
await new Promise((ok) => {
  const n = node();
  const c = clock(n, 400, () => { out.again = Math.round(performance.now() - t2); ok(); });
  setTimeout(() => c.again(400), 300);
});
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class Clock(unittest.TestCase):
    def test_time_holds_and_starts_again(self):
        start = JS.index("const CLOCKS = new Set();")
        head = JS[start:JS.index("function clock(")]
        code = CLOCK_RUN % (head, fn("function clock("))
        r = subprocess.run(["node", "--input-type=module", "-e", code], capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertTrue(250 <= out["plain"] <= 600, out)
        self.assertTrue(700 + 1400 <= out["held"] <= 700 + 1900, out)     # held, then 1.5 s after the pointer left
        self.assertTrue(650 <= out["again"] <= 1000, out)                  # 300 ms, then a fresh 400 ms


if __name__ == "__main__":
    unittest.main()
