"""Tests for RFC 2177 IMAP IDLE real-time push in glintmail_app.py."""
import os
import socket
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import glintmail_app as A  # noqa: E402


class FakeImapIdle:
    def __init__(self, sock, capabilities=("IMAP4REV1", "IDLE")):
        self.sock = sock
        self.capabilities = capabilities
        self._rfile = sock.makefile("rb")
        self.sent = []
        self._n = 0

    def select(self, mailbox, readonly=False):
        return "OK", [b"1"]

    def _new_tag(self):
        self._n += 1
        return f"T{self._n}".encode("ascii")

    def send(self, data):
        self.sent.append(data)
        self.sock.sendall(data)

    def readline(self):
        return self._rfile.readline()


class ImapIdle(unittest.TestCase):
    def test_unsupported_server_returns_false(self):
        s1, s2 = socket.socketpair()
        try:
            m = FakeImapIdle(s1, capabilities=("IMAP4REV1",))
            wake, stop = threading.Event(), threading.Event()
            self.assertFalse(A.imap_idle_wait(m, "INBOX", wake, stop, timeout=2.0))
        finally:
            s1.close(); s2.close()

    def test_server_push_wakes_immediately_and_sends_done(self):
        s1, s2 = socket.socketpair()
        try:
            m = FakeImapIdle(s1)
            wake, stop = threading.Event(), threading.Event()
            seen = []

            def server():
                sf = s2.makefile("rb")
                cmd = sf.readline()
                seen.append(cmd)
                s2.sendall(b"+ idling\r\n")
                time.sleep(0.05)
                s2.sendall(b"* 42 EXISTS\r\n")
                done = sf.readline()
                seen.append(done)
                s2.sendall(b"T1 OK IDLE terminated\r\n")

            th = threading.Thread(target=server, daemon=True)
            th.start()
            t0 = time.monotonic()
            ok = A.imap_idle_wait(m, "INBOX", wake, stop, timeout=5.0)
            dt = time.monotonic() - t0
            th.join(timeout=2.0)
            self.assertTrue(ok)
            self.assertLess(dt, 1.0)
            self.assertIn(b"IDLE\r\n", seen[0])
            self.assertEqual(seen[1], b"DONE\r\n")
        finally:
            s1.close(); s2.close()

    def test_local_wake_stops_idle_cleanly(self):
        s1, s2 = socket.socketpair()
        try:
            m = FakeImapIdle(s1)
            wake, stop = threading.Event(), threading.Event()

            def server():
                sf = s2.makefile("rb")
                sf.readline()
                s2.sendall(b"+ idling\r\n")
                done = sf.readline()
                if done == b"DONE\r\n":
                    s2.sendall(b"T1 OK IDLE terminated\r\n")

            th = threading.Thread(target=server, daemon=True)
            th.start()
            threading.Timer(0.08, wake.set).start()
            t0 = time.monotonic()
            ok = A.imap_idle_wait(m, "INBOX", wake, stop, timeout=5.0)
            dt = time.monotonic() - t0
            th.join(timeout=2.0)
            self.assertTrue(ok)
            self.assertLess(dt, 1.5)
        finally:
            s1.close(); s2.close()


if __name__ == "__main__":
    unittest.main()
