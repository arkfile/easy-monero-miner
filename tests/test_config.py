import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from easy_monero_miner.settings import Settings
from easy_monero_miner.xmrig_config import assert_single_pool_config, build_xmrig_config, write_xmrig_config


class ConfigTests(unittest.TestCase):
    def _settings(self, **kwargs):
        data = dict(
            pool_url="127.0.0.1:3333",
            wallet="48TestWalletAddressForUnitTestsOnlyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
            worker="test-rig",
            threads=1,
            duty_enabled=False,
            duty_min=40,
            duty_max=60,
            tls=False,
        )
        data.update(kwargs)
        return Settings(**data)

    def test_single_pool_and_no_http(self):
        config = build_xmrig_config(self._settings())
        assert_single_pool_config(config)
        self.assertEqual(len(config["pools"]), 1)
        self.assertEqual(config["pools"][0]["url"], "127.0.0.1:3333")
        self.assertFalse(config["http"]["enabled"])
        self.assertEqual(config["http"]["port"], 0)
        self.assertEqual(config["donate-level"], 0)
        self.assertFalse(config["pools"][0]["daemon"])
        self.assertTrue(config["cpu"]["huge-pages"])
        self.assertFalse(config["randomx"]["wrmsr"])
        self.assertFalse(config["randomx"]["rdmsr"])

    def test_sudo_launch_enables_msr_writes(self):
        with mock.patch("easy_monero_miner.xmrig_config.privileged_boost", return_value=True):
            config = build_xmrig_config(self._settings())
        self.assertTrue(config["cpu"]["huge-pages"])
        self.assertTrue(config["randomx"]["wrmsr"])
        self.assertTrue(config["randomx"]["rdmsr"])

    def test_rejects_xmrig_donation_pool(self):
        with self.assertRaises(ValueError):
            build_xmrig_config(self._settings(pool_url="donate.v2.xmrig.com:3333"))

    def test_write_config_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "xmrig.json"
            write_xmrig_config(self._settings(threads=1), path)
            loaded = json.loads(path.read_text(encoding="utf-8"))
            assert_single_pool_config(loaded)


if __name__ == "__main__":
    unittest.main()
