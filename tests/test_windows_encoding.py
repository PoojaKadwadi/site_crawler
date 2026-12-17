"""Lighthouse output is UTF-8; on Windows Python would decode it as cp1252 and crash on bytes like 0x9d (seen on a real site)."""
import subprocess
import sys
import unittest
from unittest import mock

from seo import lighthouse


class LighthouseEncoding(unittest.TestCase):
    def _run_with(self, fake):
        ready = {"ready": True, "problems": [], "chrome": "/x/chrome"}
        with mock.patch.object(lighthouse, "status", return_value=ready), mock.patch.object(lighthouse.subprocess, "run", side_effect=fake):
            return lighthouse.run_local("https://example.com/")

    def test_utf8_requested(self):
        seen = {}
        def fake(args, **kw):
            seen.update(kw)
            return subprocess.CompletedProcess(args, 1, stdout="", stderr="boom")
        self._run_with(fake)
        self.assertEqual(seen.get("encoding"), "utf-8")
        self.assertEqual(seen.get("errors"), "replace")

    def test_missing_stdout_is_a_clear_error(self):
        # when the reader thread dies, stdout comes back as None; that used to raise "argument of type 'NoneType'..."
        res = self._run_with(lambda args, **kw: subprocess.CompletedProcess(args, 1, stdout=None, stderr=None))
        self.assertIn("couldn't test this page", res["error"])

    def test_cp1252_undecodable_byte_survives(self):
        # a real child process printing UTF-8 that cp1252 can't decode (0x9d), read the way run_local reads it
        code = "import sys; sys.stdout.buffer.write('{\"t\": \"caf\\u00e9 \\u201d \\u009d\"}'.encode('utf-8'))"
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertIn("café", r.stdout)


if __name__ == "__main__":
    unittest.main()
