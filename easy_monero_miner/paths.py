"""Filesystem locations for config and the bundled miner binary."""

from __future__ import annotations

import os
import pwd
from pathlib import Path


APP_NAME = "easy-monero-miner"


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def sudo_invoker() -> tuple[int, int, Path] | None:
    """Return (uid, gid, home) for the user who ran sudo, if this process is root via sudo."""
    if os.geteuid() != 0:
        return None
    name = os.environ.get("SUDO_USER", "").strip()
    if not name or name == "root":
        return None
    try:
        info = pwd.getpwnam(name)
    except KeyError:
        return None
    uid = int(os.environ.get("SUDO_UID", info.pw_uid))
    gid = int(os.environ.get("SUDO_GID", info.pw_gid))
    return uid, gid, Path(info.pw_dir)


def privileged_boost() -> bool:
    """True when a sudo launch may enable MSR writes and huge pages."""
    return sudo_invoker() is not None


def config_dir() -> Path:
    invoker = sudo_invoker()
    if invoker is not None:
        return invoker[2] / ".config" / APP_NAME
    base = os.environ.get("XDG_CONFIG_HOME")
    if base:
        return Path(base) / APP_NAME
    return Path.home() / ".config" / APP_NAME


def prepare_config_dir() -> Path:
    """Create the config directory and keep it owned by the invoking user under sudo."""
    directory = config_dir()
    parent = directory.parent
    parent_existed = parent.exists()
    directory.mkdir(parents=True, exist_ok=True)
    invoker = sudo_invoker()
    if invoker is not None:
        uid, gid, _home = invoker
        if not parent_existed:
            os.chown(parent, uid, gid)
        os.chown(directory, uid, gid)
    os.chmod(directory, 0o700)
    return directory


def own_config_file(path: Path) -> None:
    invoker = sudo_invoker()
    if invoker is not None:
        uid, gid, _home = invoker
        os.chown(path, uid, gid)
    os.chmod(path, 0o600)


def user_config_path() -> Path:
    return config_dir() / "settings.json"


def xmrig_config_path() -> Path:
    return config_dir() / "xmrig.json"


def find_xmrig() -> Path:
    """Return only a miner binary shipped with this app."""
    candidates = []
    appdir = os.environ.get("APPDIR")
    if appdir:
        candidates.append(Path(appdir) / "usr" / "bin" / "xmrig")
    root = project_root()
    candidates.extend(
        [
            root / "bin" / "xmrig",
            root / "usr" / "bin" / "xmrig",
            root / "vendor" / "xmrig" / "build" / "xmrig",
        ]
    )
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return path
    raise FileNotFoundError(
        "Patched xmrig binary not found. Run scripts/build-xmrig.sh first."
    )
