"""Desktop memory and refresh regression tests. No server or account needed."""
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_app import A, OwnBackend


class ReaderBudget(OwnBackend):
    def test_html_cache_counts_allocated_bytes_and_keeps_recent_entries(self):
        b = self.b
        for char in ('A', '中', '😀'):
            b.built.clear()
            html = char + 'x' * 1000
            b.BUILT_BYTES = 2 * sys.getsizeof(html)
            for i in range(3):
                b.cache_message(i, {'html': html[:-1] + str(i)})
            self.assertEqual(list(b.built), [1, 2])
            self.assertLessEqual(sum(sys.getsizeof(v['html']) for v in b.built.values()), b.BUILT_BYTES)
            b.cache_message(1, {'html': html})
            b.cache_message(3, {'html': html})
            self.assertEqual(list(b.built), [1, 3])
            b.cache_message(4, {'html': html * 3})
            self.assertEqual(list(b.built), [1, 3])

    def test_small_mail_count_is_bounded(self):
        for i in range(45):
            self.b.cache_message(i, {'html': str(i)})
        self.assertEqual(list(self.b.built), list(range(5, 45)))


class InboxRefresh(OwnBackend):
    def test_only_metadata_changed_and_external_changes(self):
        b = self.b
        args = {'folder': 'inbox', 'watch_inbox': True}
        page = b.api_list(args)
        stamp = page['inbox_stamp']
        rev = b.rev
        db = sqlite3.connect(os.path.join(self.home, 'index.db'))
        self.addCleanup(db.close)
        db.execute("insert or replace into meta values('last_sync','12345')")
        db.commit()
        status = b.api_status({'rev': rev, 'inbox_stamp': stamp})
        self.assertGreater(status['rev'], rev)
        self.assertEqual(status['same_inbox'], stamp)
        for expression in ("flagged=1-flagged", "subject='another subject'", "body='changed preview'"):
            db.execute("update msgs set " + expression + " where folder='INBOX'")
            db.commit()
            status = b.api_status({'rev': status['rev'], 'inbox_stamp': stamp})
            self.assertNotIn('same_inbox', status)
            stamp = b.api_list(args)['inbox_stamp']
        row = b.q("select * from msgs where folder='INBOX' limit 1")[0]
        db.execute("insert into labels values('MemoryTest', 'red', 100)")
        db.execute("insert into ltags values(?, 'MemoryTest')", (A.R.label_key(row),))
        db.commit()
        self.assertNotIn('same_inbox', b.api_status({'rev': status['rev'], 'inbox_stamp': stamp}))

    def test_no_token_for_search_other_folders_or_partial_pages(self):
        for options in ({'folder': 'drafts'}, {'unread': True}, {'limit': 1}, {'offset': 1}):
            self.assertNotIn('inbox_stamp', self.b.api_list({'watch_inbox': True, **options}))


@unittest.skipUnless(shutil.which("node"), "requires Node")
class HiddenReader(unittest.TestCase):
    def test_removed_frames_are_released_without_a_paint(self):
        src = (Path(A.__file__).parent / "app" / "app.js").read_text(encoding="utf-8")
        registry = src[src.index("const frames = new Set()"):src.index("// WebKit (the Mac app) runs")]
        factory = src[src.index("function mailFrame("):src.index("// a key for reading")]
        script = """
            const assert = require('assert').strict, timers = new Set(), observers = new Set();
            const $ = () => ({}), SANDBOX = '', frameDoc = x => x, isDark = () => false;
            const setTimeout = f => { timers.add(f); return f }, clearTimeout = f => timers.delete(f);
            const requestAnimationFrame = () => 1, cancelAnimationFrame = () => {};
            class MutationObserver {
              constructor(fn) { this.notify = fn }
              observe() { observers.add(this) }
              disconnect() { observers.delete(this) }
            }
            function el() {
              return { append() {}, addEventListener(k, f) { this[k] = f },
                removeEventListener(k, f) { if (this[k] === f) delete this[k] } };
            }
        """ + registry + factory + """
            for (let round = 0; round < 2; round++) {
              const batch = Array.from({length: 80}, () => mailFrame('test').frame);
              batch[0].isConnected = true;
              for (const observer of observers) observer.notify();
              assert.equal(frames.size, 1);
              assert.equal(timers.size, 1);
              assert.ok(batch[0].load);
              assert.ok(batch.slice(1).every(frame => !frame.load));
              batch[0].isConnected = false;
              for (const observer of observers) observer.notify();
              assert.equal(frames.size + timers.size + observers.size, 0);
            }
        """
        subprocess.run(["node", "-"], input=script, text=True, check=True, timeout=10)
