import os
import pwd
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from easy_monero_miner.paths import config_dir, sudo_invoker, xmrig_config_path
from easy_monero_miner.settings import Settings, save_settings, user_config_path
from easy_monero_miner.xmrig_config import write_xmrig_config


def _settings() -> Settings:
    return Settings(
        pool_url="127.0.0.1:3333",
        wallet="48TestWalletAddressForUnitTestsOnlyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX",
        worker="ownership-test",
        threads=1,
        duty_enabled=False,
        duty_min=40,
        duty_max=60,
        tls=True,
    )


class SudoInvokerTests(unittest.TestCase):
    def test_regular_user_is_not_treated_as_sudo(self):
        with mock.patch("easy_monero_miner.paths.os.geteuid", return_value=os.getuid() or 1000):
            with mock.patch.dict(os.environ, {"SUDO_USER": pwd.getpwuid(os.getuid()).pw_name}, clear=False):
                self.assertIsNone(sudo_invoker())

    def test_root_sudo_user_is_ignored(self):
        with mock.patch("easy_monero_miner.paths.os.geteuid", return_value=0):
            with mock.patch.dict(os.environ, {"SUDO_USER": "root"}, clear=False):
                self.assertIsNone(sudo_invoker())

    def test_sudo_invoker_resolves_the_original_account(self):
        account = pwd.getpwuid(os.getuid())
        env = {
            "SUDO_USER": account.pw_name,
            "SUDO_UID": str(account.pw_uid),
            "SUDO_GID": str(account.pw_gid),
        }
        with mock.patch("easy_monero_miner.paths.os.geteuid", return_value=0):
            with mock.patch.dict(os.environ, env, clear=False):
                invoker = sudo_invoker()
        self.assertIsNotNone(invoker)
        self.assertEqual(invoker[0], account.pw_uid)
        self.assertEqual(invoker[1], account.pw_gid)
        self.assertEqual(invoker[2], Path(account.pw_dir))


class ConfigOwnershipTests(unittest.TestCase):
    def _assert_owned_by(self, path: Path, uid: int, gid: int) -> None:
        info = path.stat()
        self.assertEqual(info.st_uid, uid, f"{path.name} owner uid")
        self.assertEqual(info.st_gid, gid, f"{path.name} owner gid")

    def _write_both(self) -> tuple[Path, Path]:
        settings_path = save_settings(_settings())
        miner_path = write_xmrig_config(_settings(), xmrig_config_path())
        return settings_path, miner_path

    def test_regular_sudo_regular_sudo_keeps_invoking_user_ownership(self):
        uid, gid = os.getuid(), os.getgid()
        with tempfile.TemporaryDirectory() as tmp:
            user_home = Path(tmp) / "invoking-user"
            root_home = Path(tmp) / "root-home"
            user_home.mkdir()
            root_home.mkdir()
            expected_dir = user_home / ".config" / "easy-monero-miner"

            regular_env = {
                "HOME": str(user_home),
                "XDG_CONFIG_HOME": str(user_home / ".config"),
            }
            sudo_env = {
                "HOME": str(root_home),
                "XDG_CONFIG_HOME": str(root_home / ".config"),
                "SUDO_USER": pwd.getpwuid(uid).pw_name,
                "SUDO_UID": str(uid),
                "SUDO_GID": str(gid),
            }

            for mode in ("regular", "sudo", "regular", "sudo"):
                if mode == "regular":
                    patches = (
                        mock.patch("easy_monero_miner.paths.sudo_invoker", return_value=None),
                        mock.patch.dict(os.environ, regular_env, clear=False),
                    )
                else:
                    patches = (
                        mock.patch(
                            "easy_monero_miner.paths.sudo_invoker",
                            return_value=(uid, gid, user_home),
                        ),
                        mock.patch.dict(os.environ, sudo_env, clear=False),
                    )
                with patches[0], patches[1]:
                    self.assertEqual(config_dir(), expected_dir)
                    settings_path, miner_path = self._write_both()

                self.assertEqual(settings_path, expected_dir / "settings.json")
                self.assertEqual(miner_path, expected_dir / "xmrig.json")
                self.assertFalse((root_home / ".config").exists())
                self._assert_owned_by(expected_dir, uid, gid)
                self._assert_owned_by(settings_path, uid, gid)
                self._assert_owned_by(miner_path, uid, gid)
                self.assertEqual(stat.S_IMODE(expected_dir.stat().st_mode), 0o700)
                self.assertEqual(stat.S_IMODE(settings_path.stat().st_mode), 0o600)
                self.assertEqual(stat.S_IMODE(miner_path.stat().st_mode), 0o600)

            self.assertEqual(user_config_path().name, "settings.json")


if __name__ == "__main__":
    unittest.main()
