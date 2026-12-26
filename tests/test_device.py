"""Tests for the device program. They need nothing but Python."""
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "device"))
from agni_netra import Alarm, request_url  # noqa: E402


class AlarmTest(unittest.TestCase):
    def test_one_picture_is_not_enough(self):
        alarm = Alarm(limit=0.65, frames=3, quiet=60)
        self.assertEqual([alarm.see(s, t) for t, s in enumerate([[0.9], [0.9], [0.1], [0.9], [], [0.7], [0.2, 0.7], [0.65]])], [False] * 7 + [True])

    def test_quiet_after_a_message(self):
        alarm = Alarm(limit=0.65, frames=1, quiet=60)
        self.assertEqual([alarm.see([0.9], t) for t in (0, 1, 59, 60, 61, 120)], [True, False, False, True, False, True])


class RequestTest(unittest.TestCase):
    def test_the_firmware_understands_it(self):
        """Reads the request the way firmware.ino does."""
        firmware = (ROOT / "device/firmware.ino").read_text()
        self.assertIn('header.indexOf("GET /firedetected")', firmware)
        self.assertIn('header.indexOf("+977")', firmware)
        url = request_url("http://192.168.1.50/", "+9770000000000", "Smoke_71_percent_at_14:05")
        header = "GET " + re.sub(r"^http://[^/]+", "", url) + " HTTP/1.1\r\n"
        self.assertTrue(header.startswith("GET /firedetected?"))
        start = header.index("+977")
        self.assertEqual(header[start:start + 14], "+9770000000000")
        self.assertIn("data=Smoke_71_percent_at_14:05", header)


if __name__ == "__main__":
    unittest.main()
