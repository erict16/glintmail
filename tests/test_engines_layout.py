"""Alignment, measured in both engines the app runs in: WebKit (the Mac app) and Chromium (the Windows app).

Every Settings page and the main window are opened at several window sizes, odd and even, and their boxes are
measured. The check fails when:
  - a box with an edge or a fill (a button, a switch, a thumb, a dialog) lands on a fraction of a pixel: the engine
    then draws that edge between screen pixels, soft or a pixel off (the cause of every Settings misalignment so far;
    app.js keepWholePixels rounds such boxes, and a new kind of box belongs in its list);
  - a segmented control's buttons differ in height or top, its track is not even on all four sides, or its thumb
    is not exactly on the lit button;
  - an icon and its words are not centred on each other;
  - the Settings menu's icons are not on one centre line, or a page's rows do not start where its title starts;
  - the space between a page's rows is not the same all the way down.
Runs like tests/test_engines_settings.py: WebKit needs a Mac with swiftc, Chromium needs Node 22+ and Chrome, Edge
or Chromium. A missing engine is skipped. Pictures go to $GLINTMAIL_ENGINE_SHOTS when it is set."""
import json, os, subprocess, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_engines_settings import Demo, ENGINES, chromium, node_ok   # noqa: E402

SIZES = [(1280, 820), (959, 701), (1001, 577)]

SCRIPT = r"""
(function go(n) {
  if (!document.querySelector('#rows .row')) return setTimeout(() => go(n), 100);
  const mac = /Mac/.test(navigator.platform || navigator.userAgent);
  const R = (e) => e.getBoundingClientRect();
  const vis = (e) => { const r = R(e); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const words = (e) => { const g = document.createRange(); g.selectNodeContents(e); return g.getClientRects()[0] || R(e); };
  const frac = (v) => Math.abs(v - Math.round(v)) > 0.01;
  const name = (e) => (typeof e.className === 'string' && e.className.trim() ? e.className.trim().split(/\s+/)[0] : e.tagName.toLowerCase());
  const out = { pages: [], issues: [] };
  const say = (where, what, d) => out.issues.push(where + ': ' + what + ' ' + JSON.stringify(d));
  const r2 = (v) => Math.round(v * 100) / 100;

  // boxes with an edge or a fill must sit on whole pixels (tiny marks drawn on purpose at a size are left out)
  function whole(where, root) {
    for (const e of root.querySelectorAll('*')) {
      if (!vis(e) || e.closest('svg, iframe, .doc-body, .rd-body')) continue;
      const cs = getComputedStyle(e);
      if (cs.borderTopWidth === '0px' && cs.borderLeftWidth === '0px' && cs.backgroundColor === 'rgba(0, 0, 0, 0)' && cs.boxShadow === 'none') continue;
      const r = R(e);
      if (r.width < 4 && r.height < 4) continue;
      if (frac(r.left) || frac(r.top) || frac(r.width) || frac(r.height)) say(where, 'box on a fraction of a pixel', [name(e), r2(r.left), r2(r.top), r2(r.width), r2(r.height)]);
    }
  }
  function centred(where, root) {
    for (const b of root.querySelectorAll('button, label, .row')) {
      if (!vis(b)) continue;
      const ic = b.querySelector(':scope > svg, :scope > .i');
      const sp = [...b.querySelectorAll(':scope > span')].find((s) => s.textContent.trim() && !s.classList.contains('seg-thumb') && !s.classList.contains('i'));
      if (!ic || !sp || !vis(ic)) continue;
      const a = R(ic), t = words(sp), d = (a.top + a.height / 2) - (t.top + t.height / 2);
      if (Math.abs(d) > 1) say(where, 'icon and words off centre', [b.textContent.trim().slice(0, 24), r2(d)]);
    }
  }
  function segs(where, root) {
    for (const s of root.querySelectorAll('.seg')) {
      if (!vis(s)) continue;
      const bs = [...s.querySelectorAll(':scope > button')].filter(vis), sr = R(s);
      if (!bs.length) continue;
      if (new Set(bs.map((b) => r2(R(b).top) + '/' + r2(R(b).height))).size > 1) say(where, 'segmented buttons uneven', bs.map((b) => [r2(R(b).top), r2(R(b).height)]));
      const f = R(bs[0]), l = R(bs[bs.length - 1]);
      const pads = [f.left - sr.left, sr.right - l.right, f.top - sr.top, sr.bottom - f.bottom].map(r2);
      if (Math.max(...pads) - Math.min(...pads) > 0.01) say(where, 'segmented track uneven (left right top bottom)', [s.textContent.trim().slice(0, 30), pads]);
      const t = s.querySelector('.seg-thumb'), on = s.querySelector('button.on');
      if (t && on) { const a = R(t), b = R(on);
        if (Math.abs(a.left - b.left) + Math.abs(a.right - b.right) + Math.abs(a.top - b.top) + Math.abs(a.bottom - b.bottom) > 0.01) say(where, 'thumb off the lit button', [[a.left, a.top, a.width, a.height].map(r2), [b.left, b.top, b.width, b.height].map(r2)]); }
    }
  }
  function page(where, body) {
    const h2 = body.querySelector('h2'), form = body.querySelector('.form');
    if (!h2 || !form) return;
    const x0 = words(h2).left, kids = [...form.children].filter(vis);
    for (const c of kids) if (Math.abs(R(c).left - x0) > 0.5) say(where, 'row does not start where the title starts', [name(c), r2(R(c).left - x0)]);
    const gaps = []; for (let i = 1; i < kids.length; i++) gaps.push(r2(R(kids[i]).top - R(kids[i - 1]).bottom));
    if (new Set(gaps).size > 1) say(where, 'rows unevenly spaced', gaps);
  }
  function nav(where) {
    const cs = [...document.querySelectorAll('.settings-nav button')].map((b) => b.querySelector('.i')).filter((i) => i && vis(i)).map((i) => r2(R(i).left + R(i).width / 2));
    if (new Set(cs).size > 1) say(where, 'menu icons not on one centre line', cs);
  }

  // the main window, a mail open
  if (!window.__opened) { window.__opened = 1; document.querySelector('#rows .row').click(); return setTimeout(() => go(n), 900); }
  if (!window.__main) {
    window.__main = 1;
    whole('main window', document.querySelector('#app')); centred('main window', document.querySelector('#app')); segs('main window', document.querySelector('#app'));
    document.dispatchEvent(new KeyboardEvent('keydown', { key: ',', metaKey: mac, ctrlKey: !mac, bubbles: true }));
  }
  if (document.querySelectorAll('.settings-nav button').length < 5) return n > 0 ? setTimeout(() => go(n - 1), 150) : (window.__out = 'no settings');
  // then every Settings page in turn
  const count = document.querySelectorAll('.settings-nav .nav-item').length;
  (function step(i, k) {
    if (i >= count) { window.__out = JSON.stringify(out); return; }
    const b = document.querySelectorAll('.settings-nav .nav-item')[i];
    if (!b.classList.contains('on')) { b.click(); return setTimeout(() => step(i, k), 150); }
    if (k > 0) return setTimeout(() => step(i, k - 1), 150);       // the page fades in and settles
    const where = 'Settings > ' + b.textContent.trim();
    out.pages.push(where);
    const sheet = document.querySelector('.settings-body').closest('.sheet');
    whole(where, sheet.parentElement); centred(where, sheet); segs(where, sheet); page(where, document.querySelector('.settings-body')); nav(where);
    step(i + 1, 3);
  })(0, 3);
})(60)
"""


class Layout:
    engine = ""

    @classmethod
    def setUpClass(cls):
        cls.demo = Demo()

    @classmethod
    def tearDownClass(cls):
        cls.demo.close()

    def run_page(self, w, h):
        out_dir = os.environ.get("GLINTMAIL_ENGINE_SHOTS") or self.demo.tmp
        os.makedirs(out_dir, exist_ok=True)
        png = os.path.join(out_dir, "%s-layout-%dx%d.png" % (self.engine, w, h))
        r = subprocess.run(self.command(png, w, h), capture_output=True, text=True, timeout=180)
        line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
        self.assertTrue(line.startswith("{"), "%s run gave: %r %r" % (self.engine, r.stdout[-300:], r.stderr[-300:]))
        return json.loads(line)

    def test_everything_on_whole_pixels_and_lined_up(self):
        for text_size in (14, 15):
            self.demo.prefs(text_size=text_size, theme="light", icon="plane", accent="blue")
            for w, h in SIZES:
                with self.subTest(engine=self.engine, size="%dx%d" % (w, h), text_size=text_size):
                    m = self.run_page(w, h)
                    self.assertGreaterEqual(len(m["pages"]), 7, m["pages"])
                    self.assertEqual(m["issues"], [], "\n".join(m["issues"]))


@unittest.skipUnless(sys.platform == "darwin" and __import__("shutil").which("swiftc"), "WebKit: Mac with swiftc only")
class WebKit(Layout, unittest.TestCase):
    engine = "webkit"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.bin = os.path.join(cls.demo.tmp, "webkit")
        subprocess.run(["swiftc", "-O", os.path.join(ENGINES, "webkit.swift"), "-o", cls.bin],
                       check=True, capture_output=True, timeout=300)

    def command(self, png, w, h):
        return [self.bin, self.demo.url(), png, SCRIPT, str(w), str(h)]


# WebKit picks some defaults by the macOS SDK the app was built with: an app built with an older one gets the old
# form defaults (2px each side of every button). The shipped Mac app's launcher (PyInstaller's) says SDK 12.1, so the
# test window is also run stamped with that SDK, as the app the user runs. Missed before: Settings, Notifications.
SHIPPED_SDK = ("11.0", "12.1")


@unittest.skipUnless(sys.platform == "darwin" and __import__("shutil").which("swiftc") and __import__("shutil").which("vtool"),
                     "WebKit as the shipped app: Mac with swiftc and vtool only")
class WebKitShippedSDK(WebKit):
    engine = "webkit-sdk12"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        old = cls.bin + "-sdk12"
        subprocess.run(["vtool", "-set-build-version", "macos", *SHIPPED_SDK, "-replace", "-output", old, cls.bin],
                       check=True, capture_output=True, timeout=60)
        subprocess.run(["codesign", "-fs", "-", old], check=True, capture_output=True, timeout=60)
        cls.bin = old


@unittest.skipUnless(chromium() and node_ok(), "Chromium: needs Node 22+ and Chrome, Edge or Chromium")
class Chromium(Layout, unittest.TestCase):
    engine = "chromium"

    def command(self, png, w, h):
        return [node_ok(), os.path.join(ENGINES, "chromium.mjs"), chromium(), self.demo.url(), png, SCRIPT, str(w), str(h)]


if __name__ == "__main__":
    unittest.main()
