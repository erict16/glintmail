"""Settings > Appearance drawn by both engines the app runs in: WebKit (the Mac app, WKWebView) and Chromium (the
Windows app, Edge WebView2). The same check runs in each, so a slip in one engine is caught before anyone opens the
app; the other tests and the demo film read the source or use Chromium alone.
WebKit needs a Mac with swiftc. Chromium needs Node 22+ and Chrome, Edge or Chromium ($CHROME picks one).
An engine that is missing is skipped. A picture of each run is left in $GLINTMAIL_ENGINE_SHOTS when it is set."""
import glob, json, os, shutil, socket, subprocess, sys, tempfile, time, unittest, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ENGINES = os.path.join(HERE, "engines")

# runs in the page: open Settings (Cmd+, or Ctrl+,), go to Appearance (the 5th tab), report every picker's boxes
SCRIPT = r"""
(function go(n) {
  // the mail list is drawn by the app once it has started (and listens for keys); the page alone has none
  if (!document.querySelector('#rows .row')) return setTimeout(() => go(n), 100);
  const mac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
  // one press: Settings loads its values first, and a second press while it loads would open it again on Account
  if (!window.__asked) {
    window.__asked = true;
    document.dispatchEvent(new KeyboardEvent('keydown', { key: ',', metaKey: mac, ctrlKey: !mac, bubbles: true }));
  }
  if (document.querySelectorAll('.settings-nav button').length < 5)
    return n > 0 ? setTimeout(() => go(n - 1), 150) : (window.__out = 'no settings');
  // a slow machine draws the page a while after the click, and a sheet opening at start can replace it:
  // click Appearance until its pickers are there, not for a fixed time
  (function measure(k) {
    // the icons are a fixed 52px, so their pictures need not have loaded (a hidden WebKit window never loads them)
    const ready = document.querySelector('.settings-body .seg') && document.querySelectorAll('.icon-opt').length;
    if (!ready && k > 0) {
      const nav = document.querySelectorAll('.settings-nav button');
      if (nav.length >= 5 && !document.querySelector('.icon-pick')) nav[4].click();
      return setTimeout(() => measure(k - 1), 100);
    }
    setTimeout(() => {
    const box = (e) => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; };
    window.__out = JSON.stringify({
      segs: [...document.querySelectorAll('.settings-body .seg')].map((s) => ({
        on: [...s.querySelectorAll('button.on')].map((b) => [b.textContent.trim(), box(b)]),
        thumbs: [...s.querySelectorAll('.seg-thumb')].map((t) => [t.parentElement.textContent.trim(), box(t)]) })),
      icons: [...document.querySelectorAll('.icon-opt')].map((b) => [b.classList.contains('on'), box(b)]),
      accents: document.querySelectorAll('.accent-opt.on').length,
    });
    }, 200);
  })(100);
})(60)
"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def chromium():
    """A Chromium to test with: $CHROME, else Chrome, Edge or Chromium where they install themselves."""
    if os.environ.get("CHROME"):
        return os.environ["CHROME"]
    pf = [os.environ.get(k, "") for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    places = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
              "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    places += [os.path.join(p, *x) for p in pf if p for x in (("Google", "Chrome", "Application", "chrome.exe"),
                                                              ("Microsoft", "Edge", "Application", "msedge.exe"))]
    places += sorted(glob.glob(os.path.expanduser(
        "~/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-*/chrome-headless-shell")))
    places += [shutil.which(n) or "" for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                                               "microsoft-edge")]
    return next((p for p in places if p and os.path.exists(p)), None)


def node_ok():
    node = shutil.which("node")
    if not node:
        return None
    r = subprocess.run([node, "-e", "process.stdout.write(typeof WebSocket)"], capture_output=True, text=True)
    return node if r.stdout == "function" else None     # Node 22+: WebSocket is built in


class Demo:
    """The app's demo mailbox on a local port, in a folder of its own."""
    def __init__(self):
        self.tmp = tempfile.mkdtemp()
        cfg = os.path.join(self.tmp, "config.json")
        with open(cfg, "w") as f:
            json.dump({"data_dir": os.path.join(self.tmp, "data")}, f)
        self.port, self.token = free_port(), "engine-test"
        env = dict(os.environ, GLINTMAIL_CONFIG=cfg, GLINTMAIL_APP_TOKEN=self.token)
        self.proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "glintmail_app.py"), "--demo", "--demo-lang",
                                      "en", "--browser", "--no-open", "--port", str(self.port)], env=env, cwd=ROOT,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(150):
            try:
                urllib.request.urlopen(self.url_root(), timeout=1)
                break
            except OSError:
                time.sleep(0.1)

    def url_root(self):
        return "http://127.0.0.1:%d/" % self.port

    def url(self):
        return self.url_root() + "#t=" + self.token

    def prefs(self, **p):
        req = urllib.request.Request(self.url_root() + "api/prefs", json.dumps(p).encode(),
                                     {"X-Token": self.token, "Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=5).read()

    def close(self):
        self.proc.terminate()
        self.proc.wait(10)
        shutil.rmtree(self.tmp, ignore_errors=True)


class Appearance:
    """The checks, the same in every engine; a subclass says how to run a page in its engine."""
    engine = ""

    @classmethod
    def setUpClass(cls):
        cls.demo = Demo()

    @classmethod
    def tearDownClass(cls):
        cls.demo.close()

    def measure(self, name):
        out_dir = os.environ.get("GLINTMAIL_ENGINE_SHOTS") or self.demo.tmp
        os.makedirs(out_dir, exist_ok=True)
        r = subprocess.run(self.command(os.path.join(out_dir, "%s-%s.png" % (self.engine, name))),
                           capture_output=True, text=True, timeout=120)
        line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
        self.assertTrue(line.startswith("{"), "%s run gave: %r %r" % (self.engine, r.stdout[-300:], r.stderr[-300:]))
        return json.loads(line)

    def check(self, m, size):
        self.assertTrue(m["segs"])
        for s in m["segs"]:
            self.assertEqual(len(s["on"]), 1, "one item lit: %s" % s)
            self.assertEqual(len(s["thumbs"]), 1, s)
            (label, b), (tl, t) = s["on"][0], s["thumbs"][0]
            self.assertEqual(label, tl, "the thumb sits on the lit item")
            for x, y in zip(b, t):
                self.assertAlmostEqual(x, y, delta=0.5, msg="thumb off the lit item: %s vs %s" % (b, t))
        self.assertIn(str(size), [s["on"][0][0] for s in m["segs"]], "text size %s is lit" % size)
        self.assertEqual(sum(on for on, _ in m["icons"]), 1)
        self.assertEqual(len({round(b[3], 1) for _, b in m["icons"]}), 1, "app icon rows are even: %s" % m["icons"])
        self.assertEqual(m["accents"], 1)

    def test_every_text_size_the_keys_reach_is_lit(self):
        # Cmd+ and Cmd- step through 12-20; 15 was saved this way and the picker showed nothing lit
        for size in (12, 14, 15, 20):
            with self.subTest(engine=self.engine, size=size):
                self.demo.prefs(text_size=size, theme="light", icon="plane")
                self.check(self.measure("appearance-%d" % size), size)


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "WebKit: Mac with swiftc only")
class WebKit(Appearance, unittest.TestCase):
    engine = "webkit"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.bin = os.path.join(cls.demo.tmp, "webkit")
        subprocess.run(["swiftc", "-O", os.path.join(ENGINES, "webkit.swift"), "-o", cls.bin],
                       check=True, capture_output=True, timeout=300)

    def command(self, png):
        return [self.bin, self.demo.url(), png, SCRIPT]


@unittest.skipUnless(chromium() and node_ok(), "Chromium: needs Node 22+ and Chrome, Edge or Chromium")
class Chromium(Appearance, unittest.TestCase):
    engine = "chromium"

    def command(self, png):
        return [node_ok(), os.path.join(ENGINES, "chromium.mjs"), chromium(), self.demo.url(), png, SCRIPT]


if __name__ == "__main__":
    unittest.main()
