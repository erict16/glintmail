"""The mail folder is the owner's alone (0700), as Nimbra keeps its store: others on the computer can't read it."""
import os, stat, sys, tempfile, unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail as R  # noqa: E402


@unittest.skipIf(os.name == "nt", "Windows keeps AppData per user")
class PrivateFolder(unittest.TestCase):
    def test_an_open_folder_is_closed(self):
        d = tempfile.mkdtemp()
        os.chmod(d, 0o755)
        R.keep_private(d)
        self.assertEqual(stat.S_IMODE(os.stat(d).st_mode), 0o700)

    def test_a_closed_folder_is_left_alone(self):
        d = tempfile.mkdtemp()
        os.chmod(d, 0o700)
        R.keep_private(d)
        self.assertEqual(stat.S_IMODE(os.stat(d).st_mode), 0o700)

    def test_a_missing_folder_is_no_error(self):
        R.keep_private(os.path.join(tempfile.mkdtemp(), "nope"))


if __name__ == "__main__":
    unittest.main()
