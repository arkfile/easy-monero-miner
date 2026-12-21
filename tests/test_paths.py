import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from easy_monero_miner.paths import find_xmrig


class FindXmrigTests(unittest.TestCase):
    def test_appdir_binary_is_preferred_over_missing_source_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            appdir = Path(tmp)
            binary = appdir / "usr" / "bin" / "xmrig"
            binary.parent.mkdir(parents=True)
            binary.write_text("#!/bin/sh\n", encoding="utf-8")
            binary.chmod(0o755)
            env = {
                "APPDIR": str(appdir),
                "EASY_MONERO_MINER_XMRIG": "",
            }
            with mock.patch.dict(os.environ, env, clear=False):
                os.environ.pop("EASY_MONERO_MINER_XMRIG", None)
                found = find_xmrig()
            self.assertEqual(found, binary)


if __name__ == "__main__":
    unittest.main()
