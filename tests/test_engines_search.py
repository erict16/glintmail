"""The search panel (#228) driven by its keys, and the empty pane's picture, in both engines the app runs in, on the
demo mailbox. Runs like
tests/test_engines_settings.py; a missing engine is skipped."""
import json, os, shutil, subprocess, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_engines_settings import Demo, ENGINES, chromium, node_ok   # noqa: E402

TOOLS = r"""
const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const until = async (f) => { for (let k = 0; k < 100; k++) { if (f()) return true; await wait(50); } return false; };
const mac = /Mac/.test(navigator.platform || navigator.userAgent);
const key = (k, more = {}) => (document.activeElement || document.body).dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true, ...more }));
const mod = (k) => key(k, { metaKey: mac, ctrlKey: !mac });
const type = (v) => { const i = $('.sp input'); i.value = v; i.dispatchEvent(new InputEvent('input', { bubbles: true })); };
const items = () => $$('.sp-item').length;
const errors = [];
addEventListener('error', (e) => errors.push(e.message));
addEventListener('unhandledrejection', (e) => errors.push(String(e.reason)));
"""

FLOW = "(async () => {" + TOOLS + r"""
const out = {};
try {
  await until(() => $('#rows .row'));
  await wait(700);
  const list = () => $$('#rows .row').length, all = list(), box = () => JSON.stringify($('.list-col').getBoundingClientRect());
  const was = box();
  // Enter pressed before the words were looked up opens what they find, not something older
  mod('k'); out.focus = document.activeElement === $('.sp input'); out.still = box() === was;
  type('INV-0006'); key('Enter');
  await until(() => $('.doc-subject')); await wait(300);
  out.opened = $('.doc-subject').textContent; out.closed = !$('.sp'); out.list = list() === all;
  out.marks = $$('#pane mark').length; out.listMarks = $$('#rows mark').length;
  // opened again: the last words, selected; the arrows walk; Esc leaves the open mail, the list and its place alone
  $('#rows').scrollTop = 90; $('#rows').focus({ preventScroll: true });
  mod('k'); await until(items);
  const i = $('.sp input'); out.kept = [i.value, i.selectionStart, i.selectionEnd];
  type('PO-1234'); await until(() => items() > 1);
  key('ArrowDown'); out.at = $$('.sp-item').indexOf($('.sp-item.on')); out.active = i.getAttribute('aria-activedescendant') === $('.sp-item.on').id;
  for (let k = 0; k < 60; k++) key('ArrowDown');
  const r = $('.sp-item.on').getBoundingClientRect(), l = $('.sp-list').getBoundingClientRect();
  out.seen = r.bottom <= l.bottom + 1 && r.top >= l.top - 1;
  key('Escape'); await wait(250);
  out.esc = [!$('.sp'), $('.doc-subject').textContent === out.opened, $('#rows').scrollTop, document.activeElement.id];
  // a person, back, then the results as the list, and the list cleared
  mod('k'); type('@example'); mod('3'); await until(() => $('.sp .find-row')); key('Enter');
  await until(() => $('.sp .person-card')); out.person = items() > 0;
  key('Escape'); await until(() => !$('.sp .person-card')); out.back = !!$('.sp');
  mod('1'); type('PO-1234'); await wait(500); mod('Enter');
  await until(() => $('#rows mark')); out.inList = [$('#search').value, list() < all];
  key('Escape'); await until(() => list() === all); out.cleared = [$('#search').value, list() === all];
  // a mail being written: a search given up leaves its text and caret as they were
  key('c'); await until(() => $('.compose .editor'));
  await wait(300);
  const e = $('.compose .editor'); e.focus(); document.execCommand('insertText', false, 'hello world');
  const t = document.createTreeWalker(e, 4).nextNode(), g = document.createRange(), s = getSelection();
  g.setStart(t, 5); g.collapse(true); s.removeAllRanges(); s.addRange(g);
  // Search clicked: focus is still in the text when the panel opens (a button takes none in WebKit)
  $('#search-btn').click(); type('PO'); await wait(400);
  $('.sp-scrim').dispatchEvent(new MouseEvent('mousedown', { bubbles: true, cancelable: true })); await wait(250);
  document.execCommand('insertText', false, '!');
  out.compose = [e.isConnected, e.innerText.trim().startsWith('hello! world')];
  // letters still open in an input method are neither searched nor sent on by Enter
  $('#search-btn').click(); await until(items); type(''); await until(() => !items());
  const n = $('.sp input'); n.value = 'po'; n.dispatchEvent(new InputEvent('input', { bubbles: true, isComposing: true }));
  key('Enter', { isComposing: true, keyCode: 229 }); await wait(400);
  out.ime = [!!$('.sp'), items()];
  n.dispatchEvent(new CompositionEvent('compositionend', { bubbles: true })); out.imeDone = await until(items);
  key('Escape'); await wait(250);
  // a dialog is not swept away by the search key
  mod(','); await until(() => $('.settings-nav')); mod('k'); await wait(50);
  out.dialog = [!!$('#layer > :not(.out) .settings-nav'), !$('.sp')];     // one that is fading away does not count
  out.keep = [...$('.settings-body select').options].map((o) => o.value);
  // a dialog opened over the panel takes its place, and Search opens again after it
  key('Escape'); await until(() => !$('#layer > *')); out.again = [];
  for (const [k, what] of [['/', '.sheet'], [',', '.settings-nav']]) {
    const steps = [];
    $('#search-btn').click(); steps.push(await until(() => document.activeElement === $('.sp input'))); mod(k);
    steps.push(await until(() => $('#layer > :not(.out) ' + what)), await until(() => !$('.sp')));
    key('Escape'); steps.push(await until(() => !$('#layer > *')));
    $('#search-btn').click(); await wait(50); steps.push(!!$('#layer > :not(.out) .sp') && document.activeElement === $('.sp input'));
    key('Escape'); steps.push(await until(() => !$('#layer > *')));
    out.again.push(steps);
  }
} catch (e) { out.failed = String(e.stack || e); }
out.errors = errors;
window.__out = JSON.stringify(out);
})()"""

SINCE = "(async () => {" + TOOLS + r"""
// the server's answer with a date limit (the demo keeps everything): the list says it too, not only the panel
const out = {}, real = window.fetch;
const since = 1767110400;
window.fetch = async (u, o) => {
  const r = await real(u, o);
  if (!/api\/search$/.test(String(u))) return r;
  const d = await r.json();
  if (JSON.parse(o.body).q) d.data.text_since = since;
  return new Response(JSON.stringify(d), { status: r.status, headers: { 'Content-Type': 'application/json' } });
};
const note = () => [...document.querySelectorAll('#rows .rows-note')].map((n) => n.textContent);
const show = async (q) => { mod('k'); await until(() => $('.sp')); type(q); await wait(500); out.panel = $('.sp-note').textContent; mod('Enter'); await until(() => !$('.sp')); await wait(500); };
try {
  await until(() => $('#rows .row')); await wait(500);
  out.folder = note();
  await show('PO-1234'); out.found = note(); out.last = $('#rows').lastElementChild.className; out.rows = $$('#rows .row').length;
  await show('zzqqxx'); out.none = note(); out.empty = !!$('.rows-empty');
  $('#rows').focus(); key('Escape'); await until(() => $$('#rows .row').length > 5); await wait(300); out.after = note();
} catch (e) { out.failed = String(e.stack || e); }
out.errors = errors;
window.__out = JSON.stringify(out);
})()"""

UNREAD_TAB = "(async () => {" + TOOLS + r"""
const out = { shown: [] }, tab = () => { const b = $('#unread-btn'); return !b.hidden && b.offsetWidth > 0; };
const go = async (b) => { b.click(); await wait(350); };
try {
  await until(() => $('#rows .row')); await wait(300);
  const count = $$('#nav .nav-item').length;
  for (let k = 0; k < 7; k++) { await go($$('#nav .nav-item')[k]); out.shown.push(tab()); }
  $('#filter-btn').click(); await wait(100); $('.menu button').click(); await wait(350);
  out.picked = [tab(), $('#unread-btn').classList.contains('on')];
  $('#head-title').click(); await wait(350); out.back = tab();
  await go($$('#nav .nav-item')[count - 1]); out.own = tab();
} catch (e) { out.failed = String(e.stack || e); }
window.__out = JSON.stringify(out);
})()"""

WELCOME = "(async () => {" + TOOLS + r"""
await until(() => $('.we-art')); await wait(300);
const b = $('.we-art').getBoundingClientRect(), p = $('.pane').getBoundingClientRect();
window.__out = JSON.stringify({ off: (b.left + b.width / 2) - (p.left + p.width / 2), wide: b.width });
})()"""

LOOK = "(async () => {" + TOOLS + r"""
await until(() => $('#rows .row')); await wait(600);
mod('k'); type(WHAT); await until(items); await wait(200);
const b = $('.sp').getBoundingClientRect();
window.__out = JSON.stringify({ w: b.width, left: b.left, right: innerWidth - b.right, bottom: innerHeight - b.bottom, page: document.documentElement.scrollWidth - innerWidth });
})()"""


class Search:
    engine = ""

    @classmethod
    def setUpClass(cls):
        cls.demo = Demo()

    @classmethod
    def tearDownClass(cls):
        cls.demo.close()

    def measure(self, name, script, size=(1280, 820)):
        out_dir = os.environ.get("GLINTMAIL_ENGINE_SHOTS") or self.demo.tmp
        os.makedirs(out_dir, exist_ok=True)
        r = subprocess.run(self.command(os.path.join(out_dir, "%s-%s.png" % (self.engine, name)), script)
                           + [str(x) for x in size], capture_output=True, text=True, encoding="utf-8", timeout=120)
        line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
        self.assertTrue(line.startswith("{"), "%s run gave: %r %r" % (self.engine, r.stdout[-300:], r.stderr[-300:]))
        return json.loads(line)

    def test_keys(self):
        m = self.measure("search-keys", FLOW)
        self.assertNotIn("failed", m, m.get("failed"))
        self.assertEqual(m["errors"], [])
        for k in ("focus", "still", "closed", "list", "active", "seen", "person", "back", "imeDone"):
            self.assertTrue(m[k], (k, m))
        self.assertIn("INV-0006", m["opened"])
        self.assertGreater(m["marks"], 0)
        self.assertEqual(m["listMarks"], 0)
        self.assertEqual(m["kept"], ["INV-0006", 0, 8])
        self.assertEqual(m["at"], 1)
        self.assertEqual(m["esc"], [True, True, 90, "rows"])
        self.assertEqual(m["inList"], ["PO-1234", True])
        self.assertEqual(m["cleared"], ["", True])
        self.assertEqual(m["compose"], [True, True])
        self.assertEqual(m["ime"], [True, 0])
        self.assertEqual(m["dialog"], [True, True])
        self.assertEqual(m["again"], [[True] * 6] * 2)
        self.assertEqual(m["keep"], ["1w", "1m", "3m", "6m", "1y", "2y", "5y", "all"])

    def test_fits(self):
        for theme, size in (("light", (1280, 820)), ("dark", (1280, 820)), ("light", (520, 640))):
            with self.subTest(theme=theme, size=size):
                self.demo.prefs(theme=theme)
                m = self.measure("search-%s-%d" % (theme, size[0]), "const WHAT = 'e';" + LOOK, size)
                self.assertAlmostEqual(m["left"], m["right"], delta=1.01)
                self.assertGreaterEqual(m["left"], 15)
                self.assertGreaterEqual(m["bottom"], 15)
                self.assertLessEqual(m["page"], 0)
                if size[0] > 1000:
                    self.assertEqual(m["w"], 660)

    def test_the_list_says_from_when_text_is_searched(self):
        m = self.measure("search-since", SINCE)
        self.assertNotIn("failed", m, m.get("failed"))
        self.assertEqual(m["errors"], [])
        self.assertIn("message text not searched", m["panel"])
        self.assertGreater(m["rows"], 0)
        self.assertEqual((m["found"], m["last"]), ([m["panel"]], "rows-note"))
        self.assertEqual((m["none"], m["empty"]), ([m["panel"]], True))
        self.assertEqual((m["folder"], m["after"]), ([], []))

    def test_unread_tab(self):
        """The Unread tab: in the Inbox and folders made by hand; elsewhere only while the filter menu's Unread is on."""
        m = self.measure("unread-tab", UNREAD_TAB)
        self.assertNotIn("failed", m, m.get("failed"))
        self.assertEqual(m["shown"][0], True)                          # Inbox
        self.assertEqual(m["shown"][1:7], [False] * 6)                 # Starred to Trash
        self.assertEqual(m["own"], True)
        self.assertEqual(m["picked"], [True, True])                    # Trash, Unread picked: the tab is there, and on
        self.assertEqual(m["back"], False)

    def test_empty_pane_picture_is_centred(self):
        m = self.measure("welcome", WELCOME)
        self.assertLessEqual(abs(m["off"]), 8)
        self.assertGreater(m["wide"], 40)


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "WebKit: Mac with swiftc only")
class WebKit(Search, unittest.TestCase):
    engine = "webkit"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.bin = os.path.join(cls.demo.tmp, "webkit")
        subprocess.run(["swiftc", "-O", os.path.join(ENGINES, "webkit.swift"), "-o", cls.bin],
                       check=True, capture_output=True, timeout=300)

    def command(self, png, script):
        return [self.bin, self.demo.url(), png, script]


@unittest.skipUnless(chromium() and node_ok(), "Chromium: needs Node 22+ and Chrome, Edge or Chromium")
class Chromium(Search, unittest.TestCase):
    engine = "chromium"

    def command(self, png, script):
        return [node_ok(), os.path.join(ENGINES, "chromium.mjs"), chromium(), self.demo.url(), png, script]


if __name__ == "__main__":
    unittest.main()
