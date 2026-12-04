"""Tests for the pure adb helpers (no device or display needed).

Run with: python -m unittest
"""
import subprocess
import unittest
from unittest import mock

import android_temp_cleaner as atc


class ParseDevicesTests(unittest.TestCase):
    def test_ready_device_with_model(self):
        out = (
            "List of devices attached\n"
            "abc123  device usb:1-1 product:begonia model:Redmi_Note_8_Pro device:begonia transport_id:1\n"
        )
        ready, unauthorized = atc.parse_devices(out)
        self.assertEqual(ready, [("abc123", "abc123 (Redmi_Note_8_Pro)")])
        self.assertEqual(unauthorized, [])

    def test_unauthorized_and_offline_are_not_ready(self):
        out = (
            "List of devices attached\n"
            "aaa unauthorized usb:1-1 transport_id:2\n"
            "bbb offline transport_id:3\n"
            "192.168.1.5:5555 device product:x model:Pixel_7 device:x\n"
        )
        ready, unauthorized = atc.parse_devices(out)
        self.assertEqual(ready, [("192.168.1.5:5555", "192.168.1.5:5555 (Pixel_7)")])
        self.assertEqual(unauthorized, ["aaa"])

    def test_daemon_start_lines_and_empty_output(self):
        out = "* daemon not running; starting now at tcp:5037\n* daemon started successfully\nList of devices attached\n\n"
        self.assertEqual(atc.parse_devices(out), ([], []))
        self.assertEqual(atc.parse_devices(""), ([], []))

    def test_missing_model_is_unknown(self):
        ready, _ = atc.parse_devices("List of devices attached\nxyz device\n")
        self.assertEqual(ready, [("xyz", "xyz (Unknown)")])


class ParseSizeTests(unittest.TestCase):
    def test_size(self):
        self.assertEqual(atc.parse_du_size("1.2G\t/data/local/tmp\n"), "1.2G")
        self.assertEqual(atc.parse_du_size(""), "Unknown")


class RunAdbTests(unittest.TestCase):
    def test_passes_a_list_without_shell(self):
        with mock.patch.object(atc.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, "ok", "")
            self.assertEqual(atc.run_adb(["-s", "a;b", "shell", "ls"]), (0, "ok", ""))
            args, kwargs = run.call_args
            self.assertEqual(args[0], ["adb", "-s", "a;b", "shell", "ls"])
            self.assertNotIn("shell", kwargs)

    def test_missing_adb(self):
        with mock.patch.object(atc.subprocess, "run", side_effect=FileNotFoundError):
            self.assertEqual(atc.run_adb(["version"])[0], -1)

    def test_timeout(self):
        with mock.patch.object(atc.subprocess, "run", side_effect=subprocess.TimeoutExpired("adb", 1)):
            self.assertEqual(atc.run_adb(["version"]), (-1, "", "Command timed out"))


if __name__ == "__main__":
    unittest.main()
