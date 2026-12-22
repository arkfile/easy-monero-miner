import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from easy_monero_miner.paths import config_dir, find_xmrig, privileged_boost


class FindXmrigTests(unittest.TestCase):
    def test_appdir_binary_is_preferred_over_missing_source_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            appdir = Path(tmp)
            binary = appdir / "usr" / "bin" / "xmrig"
            binary.parent.mkdir(parents=True)
            binary.write_text("#!/bin/sh\n", encoding="utf-8")
            binary.chmod(0o755)
            with mock.patch.dict(os.environ, {"APPDIR": str(appdir)}, clear=False):
                found = find_xmrig()
            self.assertEqual(found, binary)

    def test_system_xmrig_is_not_used(self):
        with mock.patch.dict(os.environ, {"APPDIR": "", "EASY_MONERO_MINER_XMRIG": "/usr/local/bin/xmrig"}, clear=False):
            os.environ.pop("APPDIR", None)
            with mock.patch("easy_monero_miner.paths.project_root", return_value=Path("/no/such/easy-monero-miner")):
                with self.assertRaises(FileNotFoundError):
                    find_xmrig()

    def test_sudo_config_dir_uses_invoking_user_home(self):
        fake_home = Path("/home/miner-user")
        with mock.patch("easy_monero_miner.paths.sudo_invoker", return_value=(1000, 1000, fake_home)):
            self.assertEqual(config_dir(), fake_home / ".config" / "easy-monero-miner")
            self.assertTrue(privileged_boost())

    def test_normal_launch_does_not_enable_sudo_boost(self):
        with mock.patch("easy_monero_miner.paths.os.geteuid", return_value=1000):
            self.assertFalse(privileged_boost())


if __name__ == "__main__":
    unittest.main()
