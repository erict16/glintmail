"""Offline tests for Glintmail's own new-mail sounds: how they are made, the choice in Settings, when they play."""
import io, os, re, shutil, sys, time, unittest, wave
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail_app as A  # noqa: E402
from email.utils import make_msgid  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


class Sounds(unittest.TestCase):
    def test_each_sound_is_a_short_clean_wav(self):
        for name in A.SOUNDS:
            data = A.sound_wav(name)
            with wave.open(io.BytesIO(data)) as w:
                self.assertEqual((w.getnchannels(), w.getsampwidth(), w.getframerate()), (1, 2, A.SOUND_RATE), name)
                secs = w.getnframes() / w.getframerate()
            self.assertTrue(0.3 <= secs <= 1.6, (name, secs))
            x = A.sound_samples(name)
            peak = max(abs(v) for v in x)
            self.assertTrue(0.25 <= peak <= 0.5, (name, peak))            # never loud, never clipped
            self.assertEqual(x[0], 0, name)                                # no click at the start
            self.assertLess(abs(x[-1]), 1e-3, name)                        # nor at the end
            self.assertLess(max(abs(a - b) for a, b in zip(x, x[1:])), 0.25, name)
        self.assertEqual(len({A.sound_wav(k) for k in A.SOUNDS}), len(A.SOUNDS))   # each one its own
        self.assertIs(A.sound_wav("bell"), A.sound_wav("bell"))            # made once

    def test_four_to_six_with_the_default_first(self):
        self.assertTrue(4 <= len(A.SOUNDS) <= 6)
        self.assertEqual(next(iter(A.SOUNDS)), A.SOUND_DEFAULT)
        js = read("app", "app.js")
        names = re.search(r"^const SOUNDS = \[(.*)\];$", js, re.M).group(1)
        self.assertEqual(re.findall(r'"(\w+)"', names), list(A.SOUNDS))     # the page lists the same, in order

    def test_no_sound_files_and_silent_notices(self):
        """The sounds are made by the app; the system's notices stay quiet, so a sound is never heard twice."""
        for f in os.listdir(os.path.join(ROOT, "app")):
            self.assertNotRegex(f, r"\.(wav|mp3|ogg|m4a|aiff?)$")
        self.assertIn('<audio silent="true"/>', A.toast_xml("a", "b"))
        self.assertNotIn("ms-winsoundevent", read("glintmail_app.py"))

    def test_strings_in_every_language(self):
        src = read("app", "i18n.js")
        block = src[src.index("const MORE_J_SOUND = {"):src.index("for (const [k, v] of Object.entries(MORE_J_SOUND))")]
        langs = dict(re.findall(r'^  "([\w-]+)": \{(.*)\},?$', block, re.M))
        self.assertEqual(sorted(langs), sorted(["en", "zh-Hans", "zh-Hant", "ja", "ko", "es", "fr", "de"]))
        want = {"sound", "snd_off"} | {"snd_" + k for k in A.SOUNDS}
        for lang, v in langs.items():
            self.assertEqual(set(re.findall(r"(\w+): \"", v)), want, lang)

    def test_settings_row(self):
        js = read("app", "app.js")
        self.assertIn('t("sound")', js)
        self.assertIn('["off", t("snd_off")]', js)
        self.assertIn('api("sound", { sound: k })', js)          # a pick plays it
        self.assertIn("again?.(v)", js)                          # and a click on the picked one plays it again


class Player(unittest.TestCase):
    def test_windows_plays_from_memory(self):
        if sys.platform != "win32":
            self.skipTest("Windows only")
        import winsound
        got = []
        with mock.patch.object(winsound, "PlaySound", lambda d, f: got.append((d, f))):
            A.play_sound("glintmail")
            for _ in range(100):
                if got:
                    break
                time.sleep(0.01)
        self.assertEqual(got, [(A.sound_wav("glintmail"), winsound.SND_MEMORY | winsound.SND_NODEFAULT)])

    def test_mac_plays_a_file(self):
        runs = []
        with mock.patch.object(A.sys, "platform", "darwin"), mock.patch.object(A.subprocess, "Popen", lambda a, **k: runs.append(a)):
            A.play_sound("kalimba")
        self.assertEqual(runs[0][0], "afplay")
        with open(runs[0][1], "rb") as f:
            self.assertEqual(f.read(), A.sound_wav("kalimba"))

    def test_unknown_or_failing_is_quiet(self):
        with mock.patch.object(A.subprocess, "Popen", side_effect=AssertionError("played")):
            A.play_sound("nonsense")
        with mock.patch.object(A, "sound_wav", side_effect=OSError("no")):
            A.play_sound("bell")        # never raises


class Choice(unittest.TestCase):
    """The pick is kept with the other settings; new mail plays it."""
    def setUp(self):
        cfg = A.R.CFG
        self.b = A.Backend(demo=True)
        self.home = A.R.CFG.home
        self.played = []
        p = mock.patch.object(A, "play_sound", self.played.append)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(self.done, cfg)

    def done(self, cfg):
        self.b.close()
        with self.b.dblock:
            self.b.c.close()
        shutil.rmtree(self.home, ignore_errors=True)
        A.R.CFG = cfg

    def test_pref_is_checked(self):
        self.assertNotIn("sound", self.b.prefs())
        for v in ("bell", "off", "glintmail"):
            self.assertEqual(self.b.api_prefs({"sound": v})["sound"], v)
        for v in ("../x", "", 3, None, "Bell"):
            self.assertEqual(self.b.api_prefs({"sound": v})["sound"], "glintmail")

    def test_settings_plays_a_known_sound(self):
        self.b.api_sound({"sound": "kalimba"})
        self.assertEqual(self.played, ["kalimba"])
        with self.assertRaises(A.ApiError):
            self.b.api_sound({"sound": "../../etc"})
        self.assertEqual(self.played, ["kalimba"])

    def arrive(self):
        """One new unread mail in the inbox, found by a sync of a real account."""
        b = self.b
        with b.dblock:
            b.note_new(b.c)
            ts = int(time.time())
            raw = A.demo_message("inbox", ts, ("Li Ming", "li@example.com"), [b.demo_set["me"]], [], "PO 1234", "Hi",
                                 [], make_msgid(domain="example.com"), None, None)
            b.demo_insert(A.R.CFG.folders["inbox"], raw, ts, 0, 0)
            b.demo = False
            try:
                with mock.patch.object(A.threading, "Thread"):          # no system notice
                    b.note_new(b.c)
            finally:
                b.demo = True

    def test_new_mail_plays_the_pick(self):
        with mock.patch.object(A, "windows_quiet", lambda: False):
            self.arrive()
            self.assertEqual(self.played, [A.SOUND_DEFAULT])
            self.b.api_prefs({"sound": "drop"})
            self.arrive()
            self.assertEqual(self.played, [A.SOUND_DEFAULT, "drop"])
            self.b.api_prefs({"sound": "off"})
            self.arrive()
            self.b.api_prefs({"sound": "bell", "notify": False})
            self.arrive()
        self.assertEqual(self.played, [A.SOUND_DEFAULT, "drop"])

    def test_quiet_when_windows_holds_notices(self):
        with mock.patch.object(A, "windows_quiet", lambda: True):
            self.arrive()
        self.assertEqual(self.played, [])

    def test_the_demo_is_quiet(self):
        with mock.patch.object(A, "windows_quiet", lambda: False):
            self.b.api_demo_mail({})
            self.b.api_demo_mail({})
        self.assertEqual(self.played, [])


if __name__ == "__main__":
    unittest.main()
