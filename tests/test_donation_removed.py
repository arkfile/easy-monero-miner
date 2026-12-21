import os
import subprocess
import unittest
from pathlib import Path

from easy_monero_miner.paths import find_xmrig, project_root


FORBIDDEN = (
    "donate.v2.xmrig.com",
    "donate.ssl.xmrig.com",
    "48edfHu7V9Z84YzzMa6fUueoELZ9ZRXq9VetWzYGzKt52XU5xvqgzYnDK9URnRoJMk1j8nLwEVsaSWJ4fhdUyZijBGUicoD",
)

SOURCE_SUFFIXES = {".h", ".cpp", ".c", ".json", ".cmd", ".md"}


class DonationRemovalTests(unittest.TestCase):
    def test_vendored_sources_have_no_donation_endpoints(self):
        root = project_root() / "vendor" / "xmrig"
        offenders = []
        scan_roots = [root / "src", root / "scripts", root / "doc"]
        files = []
        for scan_root in scan_roots:
            if scan_root.exists():
                files.extend(scan_root.rglob("*"))
        files.append(root / "README.md")
        for path in files:
            if not path.is_file() or path.suffix.lower() not in SOURCE_SUFFIXES:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for marker in FORBIDDEN:
                if marker in text:
                    offenders.append(f"{path}: {marker}")
        self.assertEqual(offenders, [])

    def test_donate_levels_are_zero(self):
        text = (project_root() / "vendor" / "xmrig" / "src" / "donate.h").read_text(encoding="utf-8")
        self.assertIn("kDefaultDonateLevel = 0", text)
        self.assertIn("kMinimumDonateLevel = 0", text)

    def test_network_never_starts_donate_strategy(self):
        text = (project_root() / "vendor" / "xmrig" / "src" / "net" / "Network.cpp").read_text(encoding="utf-8")
        self.assertIn("m_donate = nullptr", text)
        self.assertNotIn("m_donate = new DonateStrategy", text)

    def test_built_binary_has_no_donation_strings(self):
        try:
            binary = find_xmrig()
        except FileNotFoundError:
            self.skipTest("patched xmrig binary is not built yet")
        output = subprocess.check_output(["strings", str(binary)], text=True, errors="replace")
        for marker in FORBIDDEN:
            self.assertNotIn(marker, output)
        self.assertTrue(os.access(binary, os.X_OK))


if __name__ == "__main__":
    unittest.main()
