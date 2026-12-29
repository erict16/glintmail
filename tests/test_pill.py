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
        self.assertIn("else draftAsk(x);", fn("async function showAsks("))
        s = fn("async function draftAsk(")
        self.assertIn('toast(headOf("draft_ready"), { sub, bar: 6000, id: "ask", ms: 6000, seen: "screen"', s)

    def test_a_draft_replaced_from_the_command_line(self):
        # #215: the open draft loads again; with unsaved changes a pill asks first
        s = fn("async function draftAsk(")
        self.assertIn("c.replace === x.replaces", s)
        self.assertIn("if (!c.dirty && !c.busy) { await load();", s)
        self.assertIn('action: { label: t("load_new"), run: load }', s)
        self.assertIn('if (S.folder === "drafts") loadList({ quiet: true });', s)
        cli = read("glintmail.py")
        self.assertIn('**({"replaces": a.replace} if a.replace else {})', cli)
        self.assertIn('ask["replaces"] = x["replaces"]', read("glintmail_app.py"))
        for k in ("draft_updated", "draft_changed", "load_new"):
            self.assertEqual(read("app", "i18n.js").count(k + ":"), 8, k)

    def test_a_sent_draft_leaves_drafts_at_once(self):
        # #209: the row folds away on Send; Undo or a failed send brings it back
        s = fn("async function sendCompose(")
        self.assertIn("const back = leaveDrafts([was, r.id]);", s)
        self.assertIn("const reopen = async () => { back();", s)
        d = fn("function leaveDrafts(")
        self.assertIn("hidden.add(i)", d)
        self.assertIn("foldRows(gone)", d)
        self.assertIn("hidden.delete(i)", d)

    def test_leaving_a_draft_does_not_wait_for_its_save(self):
        # #210: the next draft opens at once; the old one saves on its own, and opens again under its new id
        s = fn("async function leaveCompose(")
        self.assertNotIn("await saveDraft", s)
        self.assertIn("if (dirty) c.lastState = composeState();", s)
        self.assertIn("LEAVING.set(was, { c, job })", s)
        self.assertIn("opts = { ...opts, id: left.c.replace }", fn("async function openCompose("))
        self.assertIn("replace: c.replace }", fn("function saveDraft("))

    def test_draft_ready_counts_down_beside_a_terminal(self):
        # #216: another app in front (the terminal that made the draft) does not stop the ring; a hidden window does
        self.assertIn("const onScreen = () => !document.hidden;", JS)
        self.assertIn('opts.seen === "screen" ? onScreen : looking', fn("function toast("))
        self.assertIn("c.seen()", JS)
        # the pill it takes the place of stops its own clock
        self.assertIn("PILLS.get(n)?.stop()", fn("function toast("))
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
        svelte = read("frontend", "src", "Toast.svelte")
        self.assertIn("role={error ? 'alert' : 'status'}", svelte)
        self.assertIn("error: !!opts.error", t)
        self.assertIn("pillKeys(node, close)", t)
        k = fn("function pillKeys(")
        self.assertIn('e.key === "Escape"', k)
        self.assertIn("K.isIME(e)", k)
        self.assertIn("e.stopPropagation()", k)

    def test_motion_glides_and_respects_less_motion(self):
        for f in ("function glide(", "function morph(", "function ring("):
            self.assertIn("REDUCED.matches", fn(f))
        self.assertIn("toast-in .34s cubic-bezier(.2, .8, .2, 1)", rule(".toast"))

    def test_quiet_motion(self):
        """Eric, 10th Dec 2026: the motion was "noisy". A short fade with a small slide; no bounce, no nod, no shake.
        18th Dec: coming and going should look better: a little growth with the slide, eased out, still no bounce."""
        self.assertIn("@keyframes toast-in { from { opacity: 0; transform: translateY(10px) scale(.96); } }", CSS)
        self.assertIn("@keyframes toast-out { to { opacity: 0; transform: translateY(6px) scale(.97); } }", CSS)
        self.assertNotIn("cubic-bezier(.2, 1.", CSS)
        self.assertNotIn("tick-in", CSS)
        self.assertNotIn("cubic-bezier(.3, 1.35", CSS)
        self.assertNotIn("translateX(-5px)", fn("function toast("))
        self.assertNotIn("scale(1.04)", fn("function toast("))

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
// a ring on the pill shows the clock's time: it stops with it and goes on from where it stood
const ring = { effect: { getTiming: () => ({ duration: 2000 }) }, currentTime: 0, state: "",
  pause() { this.state = "paused"; }, play() { this.state = "running"; } };
await new Promise((ok) => {
  const n = node();
  clock(n, 2000, ok, ring);
  out.ringStart = ring.state;
  setTimeout(() => { n.fire("pointerenter"); out.ringHeld = [ring.state, Math.round(ring.currentTime)]; }, 300);
  setTimeout(() => { n.fire("pointerleave"); out.ringFreed = [ring.state, Math.round(ring.currentTime)]; }, 800);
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
        self.assertEqual(out["ringStart"], "running", out)
        self.assertEqual(out["ringHeld"][0], "paused", out)
        self.assertTrue(250 <= out["ringHeld"][1] <= 450, out)              # it stopped where the clock stopped
        self.assertEqual(out["ringFreed"], ["running", out["ringHeld"][1]], out)   # and goes on from there


class GreyStar(unittest.TestCase):
    """Eric, 10th Dec 2026: gold first, then "星星还是改为原来的灰色吧": the star keeps the list's grey, with no glow,
    no halo, and only a short fade as it comes."""

    def test_grey(self):
        css = read("app", "style.css")
        self.assertNotIn("--gold", css)
        for rule in (".row .star-act.on { background: none; color: var(--star); }",
                     ".flag-ic { display: inline-flex; justify-content: center; color: var(--star); }",
                     ".row.on .flag-ic { color: var(--star-on); }"):
            self.assertIn(rule, css)

    def test_no_glow_no_burst(self):
        css, js = read("app", "style.css"), read("app", "app.js")
        for k in ("gold-glow", "star-burst", "drop-shadow"):
            self.assertNotIn(k, css)
        self.assertNotIn("starBurst", js)
        for f in ("function popStar(", "function popToolStar("):
            b = js[js.index(f):]
            b = b[:b.index("\n}\n")]
            self.assertIn("REDUCED.matches", b)
            self.assertNotIn("rotate", b)
            self.assertNotIn("cubic-bezier", b)



class ReviewFixes(unittest.TestCase):
    def test_closing_snapshot_survives_an_older_save(self):
        b = fn("function saveDraft(")
        self.assertIn("c.edits === edits || !c.lastState ? { ...st, replace: r.id } : { ...c.lastState, replace: r.id }", b)

    def test_scheduled_draft_is_listed_again(self):
        b = fn("async function sendCompose(")
        i = b.index('api("schedule"')
        self.assertIn("back();", b[i:b.index("return;", i)])


if __name__ == "__main__":
    unittest.main()
