"""Offline tests for the pill at the foot of the window (app.js toast, clock; style.css .toast): the one that says a
draft from the glintmail command is ready, that a mail is sending or sent, that a mail moved, or that something failed."""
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


class Pill(unittest.TestCase):
    def test_a_pill_not_a_box_with_a_line(self):
        t = rule(".toast")
        self.assertIn("border-radius: 21px", t)
        self.assertIn("height: 42px", t)
        self.assertIn("backdrop-filter", t)
        self.assertIn("-webkit-backdrop-filter", t)         # WebKit (the Mac app) wants its own name for it
        self.assertNotIn("toast-bar", JS + CSS)               # no draining line any more
        self.assertNotIn(":has(", rule(".toast"))             # older WebKit: classes, not :has()
        self.assertIn("has-lead", fn("function toast("))

    def test_draft_from_the_command_line(self):
        s = fn("async function showAsks(")
        self.assertIn('toast(headOf("draft_ready"), { sub: x.subject || t("no_subject"), icon: "square-pen"', s)
        self.assertIn('/[\\s:：]+$/u', fn("function headOf("))
        # every language's words come before the subject, so the head is never empty
        for m in re.finditer(r'draft_ready: "([^"]*)"', read("app", "i18n.js")):
            self.assertTrue(m.group(1).endswith("%s") and len(m.group(1)) > 3, m.group(1))

    def test_sending_turns_into_sent_in_place(self):
        for f in (fn("async function sendWithUndo("), fn("async function sendHeld(")):
            self.assertNotIn(".toast-bar", f)
        self.assertIn("tt.settle();", fn("async function sendWithUndo("))
        self.assertIn('tt.done(t("sent_ok"))', fn("async function sendHeld("))
        self.assertIn('tt.done(t("rsvp_sent"))', JS)
        t = fn("function toast(")
        self.assertIn("opts.bar ? ring(opts.bar)", t)
        self.assertIn('swapLead(lead("check"))', t)
        self.assertIn("stroke-dashoffset", rule(".toast-ring .left"))

    def test_the_same_words_do_not_stack(self):
        t = fn("function toast(")
        self.assertIn("n.dataset.say === say", t)
        self.assertIn("PILLS.get(twin).again()", t)
        self.assertIn("if (ms) c?.again(ms)", t)              # a pill that stays until closed is not timed by a repeat

    def test_keyboard_and_screen_reader(self):
        t = fn("function toast(")
        self.assertIn('role: opts.error ? "alert" : "status"', t)
        self.assertIn("pillKeys(node, close)", t)
        k = fn("function pillKeys(")
        self.assertIn('e.key === "Escape"', k)
        self.assertIn("K.isIME(e)", k)
        self.assertIn("e.stopPropagation()", k)

    def test_motion_glides_and_respects_less_motion(self):
        for f in ("function glide(", "function morph(", "function ring("):
            self.assertIn("REDUCED.matches", fn(f))
        self.assertIn("toast-in", rule(".toast"))
        self.assertIn("@keyframes tick-in", CSS)

    def test_no_new_mail_pill(self):
        """New mail shows in the list itself; with the window behind, the system's notice says it."""
        s = fn("function showNews(")
        self.assertNotIn("toast(", s)
        self.assertIn("notice(live", s)


CLOCK_RUN = r"""
const REDUCED = { matches: true };
const document = { hasFocus: () => true, hidden: false };
%s
%s
function node() {
  const on = {};
  return { addEventListener: (k, f) => { on[k] = f; }, fire: (k, e = {}) => on[k](e), contains: () => false };
}
const out = {};
const t0 = performance.now();
await new Promise((ok) => { clock(node(), 300, () => { out.plain = Math.round(performance.now() - t0); ok(); }); });
const t1 = performance.now();
await new Promise((ok) => {
  const n = node();
  clock(n, 300, () => { out.held = Math.round(performance.now() - t1); ok(); });
  setTimeout(() => n.fire("pointerenter"), 100);
  setTimeout(() => n.fire("pointerleave"), 700);
});
const t2 = performance.now();
await new Promise((ok) => {
  const c = clock(node(), 400, () => { out.again = Math.round(performance.now() - t2); ok(); });
  setTimeout(() => c.again(400), 300);
});
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "needs Node.js")
class Clock(unittest.TestCase):
    def test_time_holds_and_starts_again(self):
        head = JS[JS.index("const CLOCKS = new Set();"):JS.index("function clock(")]
        r = subprocess.run(["node", "--input-type=module", "-e", CLOCK_RUN % (head, fn("function clock("))],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertTrue(250 <= out["plain"] <= 600, out)
        self.assertTrue(700 + 1400 <= out["held"] <= 700 + 1900, out)     # held, then 1.5 s after the pointer left
        self.assertTrue(650 <= out["again"] <= 1000, out)                  # 300 ms, then a fresh 400 ms


if __name__ == "__main__":
    unittest.main()


class GoldStar(unittest.TestCase):
    """Eric, 10th Dec 2026: "这个星星可以变成黄色的": a starred star is gold, in the list and on the toolbar, and
    gives off a ring and sparks once as it lights up."""

    def test_gold(self):
        css = read("app", "style.css")
        self.assertEqual(css.count("--gold:"), 2)                     # light and dark
        for rule in (".row .star-act.on { background: none; color: var(--gold); }",
                     ".flag-ic { display: inline-flex; justify-content: center; color: var(--gold); }",
                     ".row.on .flag-ic { color: var(--gold); }",
                     '.icon-btn.on.fill[data-key="S"] { color: var(--gold); }'):
            self.assertIn(rule, css)

    def test_burst_once_and_quiet_when_asked(self):
        js = read("app", "app.js")
        b = js[js.index("function starBurst("):]
        b = b[:b.index("\n}\n")]
        self.assertIn("REDUCED.matches", b)
        self.assertIn("setTimeout(() => box.remove(), 800);", b)
        self.assertIn('"aria-hidden": "true"', b)
        self.assertIn("starBurst($(\".i\", s), 0.8)", js)
        self.assertIn("if (on) requestAnimationFrame(() => starBurst(", js)
