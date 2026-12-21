"""Offline tests for the Mac app updating itself from the release's .dmg (#76)."""
import hashlib, json, os, plistlib, shutil, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glintmail_app as A  # noqa: E402
from test_windows_update import FakeAnswer  # noqa: E402

DMG = b"\x00" * 4000 + b"koly" + b"\x00" * 508       # a disk image ends with its 512-byte trailer
MAC = sys.platform == "darwin"


def asset(data=DMG):
    return {"url": "https://example.invalid/glintmail-mac.dmg", "size": len(data),
            "digest": "sha256:" + hashlib.sha256(data).hexdigest()}


class DownloadDmg(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.dest = os.path.join(self.dir, "update", "glintmail-9.9.9.dmg")

    def get(self, data):
        with mock.patch.object(A.urllib.request, "urlopen", lambda *x, **k: FakeAnswer(data)):
            A.download_setup(asset(data), self.dest)

    def test_a_disk_image_is_kept(self):
        self.get(DMG)
        with open(self.dest, "rb") as f:
            self.assertEqual(f.read(), DMG)

    def test_a_download_that_is_no_disk_image_is_refused(self):
        with self.assertRaises(A.ApiError) as e:
            self.get(b"<html>rate limited</html>" * 40)
        self.assertEqual(str(e.exception), A.INSTALL_BAD_MSG)
        self.assertEqual(os.listdir(os.path.dirname(self.dest)), [])


class Offer(unittest.TestCase):
    RELEASE = {"tag_name": "v99.0.0", "html_url": "https://example.invalid/r",
               "assets": [{"name": A.SETUP_ASSET, "browser_download_url": "https://example.invalid/s.exe",
                           "size": 10, "digest": "sha256:" + "a" * 64},
                          {"name": A.MAC_ASSET, "browser_download_url": "https://example.invalid/m.dmg",
                           "size": 20, "digest": "sha256:" + "b" * 64}]}

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.app = os.path.join(self.root, "Applications", "Glintmail.app")
        os.makedirs(os.path.join(self.app, "Contents", "MacOS"))

    def check(self, exe=None, brew=False, release=None):
        b = A.Backend.__new__(A.Backend)
        b.update, b.update_at, b.update_setup = None, 0, None
        answer = FakeAnswer(json.dumps(release or self.RELEASE).encode())
        exe = exe or (self.app + "/Contents/MacOS/glintmail").replace("\\", "/")     # a Mac path, on any system
        with mock.patch.object(A, "FROZEN", True), mock.patch.object(A.sys, "platform", "darwin"), \
                mock.patch.object(A.R, "FROZEN", True, create=True), mock.patch.object(A.sys, "executable", exe), \
                mock.patch.object(A.urllib.request, "urlopen", lambda *x, **k: answer), \
                mock.patch.object(A, "brew_cask", lambda: brew):
            return b.check_update(), b

    def test_the_mac_app_updates_from_inside(self):
        up, b = self.check()
        self.assertTrue(up["install"])
        self.assertEqual(b.update_setup["url"], "https://example.invalid/m.dmg")

    def test_homebrews_copy_is_told_its_command(self):
        up, _ = self.check(brew=True)
        self.assertEqual(up.get("command"), A.BREW_UPGRADE)
        self.assertNotIn("install", up)

    def test_a_copy_on_the_disk_image_opens_the_download_page(self):
        up, _ = self.check(exe="/Volumes/Glintmail/Glintmail.app/Contents/MacOS/glintmail")
        self.assertNotIn("install", up)

    def test_a_translocated_copy_opens_the_download_page(self):
        up, _ = self.check(exe="/private/var/folders/x/AppTranslocation/1/d/Glintmail.app/Contents/MacOS/glintmail")
        self.assertNotIn("install", up)

    @unittest.skipIf(os.name != "posix" or os.geteuid() == 0, "folder permissions")
    def test_a_folder_it_may_not_write_opens_the_download_page(self):
        parent = os.path.dirname(self.app)
        os.chmod(parent, 0o555)
        self.addCleanup(os.chmod, parent, 0o755)
        up, _ = self.check()
        self.assertNotIn("install", up)

    def test_a_release_without_the_dmg_opens_the_download_page(self):
        r = dict(self.RELEASE, assets=self.RELEASE["assets"][:1])
        up, _ = self.check(release=r)
        self.assertNotIn("install", up)


@unittest.skipUnless(os.name == "posix", "the helper is a shell script")
class Swap(unittest.TestCase):
    """The helper the Mac app leaves behind: it waits for the app to quit, then swaps the new app in."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.app = self.make(os.path.join(self.root, "Applications", "Glintmail.app"), "old")
        self.new = self.make(os.path.join(self.root, "update", "glintmail-99.0.0", "Glintmail.app"), "new")
        self.script = os.path.join(self.root, "swap.sh")
        with open(self.script, "w") as f:
            # "open" is the one step a test can't take: it records what would have opened
            f.write(A.MAC_SWAP.replace('open "$app"', 'echo "$app" > "%s/opened"' % self.root))

    def make(self, path, word):
        os.makedirs(os.path.join(path, "Contents"))
        with open(os.path.join(path, "Contents", "which"), "w") as f:
            f.write(word)
        return path

    def which(self):
        with open(os.path.join(self.app, "Contents", "which")) as f:
            return f.read()

    def run_swap(self, pid):
        return subprocess.run(["/bin/sh", self.script, str(pid), self.new, self.app], capture_output=True, timeout=30)

    def test_waits_for_the_app_then_swaps_and_opens_it(self):
        app = subprocess.Popen(["sleep", "0.6"])
        threading.Thread(target=app.wait, daemon=True).start()     # reaped once it quits, as launchd does the app
        t0 = time.time()
        r = self.run_swap(app.pid)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertGreater(time.time() - t0, 0.4)
        self.assertEqual(self.which(), "new")
        self.assertFalse(os.path.exists(self.new))
        self.assertEqual(sorted(os.listdir(os.path.dirname(self.app))), ["Glintmail.app"])   # no old copy left
        with open(os.path.join(self.root, "opened")) as f:
            self.assertEqual(f.read().strip(), self.app)

    def test_a_new_app_that_is_gone_puts_the_old_one_back(self):
        shutil.rmtree(self.new)
        self.run_swap(99999999)
        self.assertEqual(self.which(), "old")
        self.assertEqual(sorted(os.listdir(os.path.dirname(self.app))), ["Glintmail.app"])
        self.assertTrue(os.path.exists(os.path.join(self.root, "opened")))     # the old app opens again


class Restart(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, True)
        b = A.Backend.__new__(A.Backend)
        b.demo, b.rev = False, 0
        b.update = {"version": "99.0.0", "install": True, "step": "ready"}
        b.update_file = os.path.join(self.home, "update", "glintmail-99.0.0", "Glintmail.app")
        os.makedirs(b.update_file)
        b.update_dir = lambda: os.path.join(self.home, "update")
        b.send_state = lambda: (0, 0)
        self.b, self.swapped, self.ran = b, [], []
        for name, value in (("run_mac_swap", lambda p, pid: self.swapped.append((p, pid))),
                            ("run_setup", lambda p, pid: self.ran.append(p)),
                            ("close_window", lambda: None)):
            p = mock.patch.object(A, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(setattr, A.WINDOW, "quit_ok", A.WINDOW.quit_ok)

    def test_restart_hands_the_new_app_to_the_helper(self):
        r = self.b.api_restart_update({})
        self.assertEqual(self.swapped, [(self.b.update_file, os.getpid())])
        self.assertEqual(self.ran, [])
        self.assertEqual(r["update"]["step"], "restarting")

    def test_what_the_update_left_goes_once_it_has_been_told(self):
        self.b.api_restart_update({})
        with open(os.path.join(self.home, "update", "swap.log"), "w") as f:
            f.write("updated")
        self.b.api_update_note_seen({})
        self.assertTrue(os.path.exists(self.b.update_file))     # still quitting: the helper needs it (#219 follow-up)
        self.b.update = None                                    # the next start
        self.b.api_update_note_seen({})
        self.assertFalse(os.path.exists(os.path.dirname(self.b.update_file)))
        self.assertFalse(os.path.exists(os.path.join(self.home, "update", "note.json")))


@unittest.skipUnless(MAC and shutil.which("hdiutil"), "needs macOS")
class Stage(unittest.TestCase):
    """The app copied out of a real disk image, and checked."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)

    def dmg(self, bundle_id=A.BUNDLE_ID, version="99.0.0", sign=True):
        src = os.path.join(self.root, "src")
        app = os.path.join(src, "Glintmail.app")
        os.makedirs(os.path.join(app, "Contents", "MacOS"))
        with open(os.path.join(app, "Contents", "Info.plist"), "wb") as f:
            plistlib.dump({"CFBundleIdentifier": bundle_id, "CFBundleShortVersionString": version,
                           "CFBundleExecutable": "glintmail", "CFBundlePackageType": "APPL"}, f)
        exe = os.path.join(app, "Contents", "MacOS", "glintmail")
        shutil.copy("/usr/bin/true", exe)
        if sign:
            subprocess.run(["codesign", "--force", "--sign", "-", app], check=True, capture_output=True)
        else:
            subprocess.run(["codesign", "--remove-signature", exe], capture_output=True)
        out = os.path.join(self.root, "r.dmg")
        subprocess.run(["hdiutil", "create", "-volname", "Glintmail", "-srcfolder", src, "-ov", "-format", "UDZO",
                        out], check=True, capture_output=True)
        return out

    def test_the_right_app_comes_out(self):
        folder = os.path.join(self.root, "update", "glintmail-99.0.0")
        new = A.mac_stage(self.dmg(), "99.0.0", folder)
        self.assertEqual(new, os.path.join(folder, "Glintmail.app"))
        self.assertTrue(os.path.isfile(os.path.join(new, "Contents", "Info.plist")))

    def assert_refused(self, dmg, version="99.0.0"):
        folder = os.path.join(self.root, "update", "glintmail-99.0.0")
        with self.assertRaises(A.ApiError) as e:
            A.mac_stage(dmg, version, folder)
        self.assertEqual(str(e.exception), A.INSTALL_BAD_MSG)
        self.assertFalse(os.path.exists(folder))

    def test_another_version_is_refused(self):
        self.assert_refused(self.dmg(version="98.0.0"))

    def test_another_app_is_refused(self):
        self.assert_refused(self.dmg(bundle_id="com.example.other"))

    def test_a_broken_signature_is_refused(self):
        self.assert_refused(self.dmg(sign=False))


@unittest.skipUnless(os.name == "posix", "a shell helper")
class FromRagdollMail(unittest.TestCase):
    """Ragdoll Mail 0.15.0 puts Glintmail in as "Ragdoll Mail.app"; once it quits, the folder takes the new name."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.old = os.path.join(self.root, "Ragdoll Mail.app")
        os.makedirs(os.path.join(self.old, "Contents"))
        self.new = os.path.join(self.root, "Glintmail.app")
        self.saved = A.SWAPPING
        self.addCleanup(setattr, A, "SWAPPING", self.saved)

    def run_helper(self, pid):
        return subprocess.run(["/bin/sh", "-c", A.MAC_RENAME, "x", str(pid), self.old, self.new], timeout=30)

    def test_renames_once_the_app_has_quit(self):
        app = subprocess.Popen(["sleep", "0.4"])
        threading.Thread(target=app.wait, daemon=True).start()
        self.run_helper(app.pid)
        self.assertEqual(os.listdir(self.root), ["Glintmail.app"])

    def test_a_glintmail_app_already_there_stays(self):
        os.makedirs(self.new)
        self.run_helper(99999999)
        self.assertEqual(sorted(os.listdir(self.root)), ["Glintmail.app", "Ragdoll Mail.app"])

    def test_only_the_old_folder_name_and_never_during_an_update(self):
        with mock.patch.object(A, "mac_app_place", return_value=self.old), mock.patch.object(A.subprocess, "Popen") as p:
            A.SWAPPING = True
            self.assertIsNone(A.mac_rename_legacy())
            A.SWAPPING = False
            self.assertEqual(A.mac_rename_legacy(), self.new)
            self.assertEqual(p.call_count, 1)
        with mock.patch.object(A, "mac_app_place", return_value=self.new), mock.patch.object(A.subprocess, "Popen") as p:
            self.assertIsNone(A.mac_rename_legacy())
            p.assert_not_called()


class Build(unittest.TestCase):
    def test_the_release_ships_the_dmg_the_app_looks_for(self):
        with open(os.path.join(os.path.dirname(__file__), "..", ".github", "workflows", "build.yml"), encoding="utf-8") as f:
            wf = f.read()
        self.assertIn(A.MAC_ASSET, wf)
        # only Glintmail's own files: no packages under Ragdoll Mail's old name on the release page
        self.assertNotIn("ragdoll", wf.lower())
        self.assertEqual(A.BUNDLE_ID, "io.github.erict16.ragdoll-mail")
        with open(os.path.join(os.path.dirname(__file__), "..", "glintmail.spec"), encoding="utf-8") as f:
            self.assertIn('bundle_identifier="%s"' % A.BUNDLE_ID, f.read())


if __name__ == "__main__":
    unittest.main()
