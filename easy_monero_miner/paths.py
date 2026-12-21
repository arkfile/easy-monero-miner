"""Filesystem locations for config and the bundled miner binary."""

from __future__ import annotations

import os
from pathlib import Path


APP_NAME = "easy-monero-miner"


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME")
    if base:
        return Path(base) / APP_NAME
    return Path.home() / ".config" / APP_NAME


def user_config_path() -> Path:
    return config_dir() / "settings.json"


def xmrig_config_path() -> Path:
    return config_dir() / "xmrig.json"


def find_xmrig() -> Path:
    env = os.environ.get("EASY_MONERO_MINER_XMRIG")
    candidates = []
    if env:
        candidates.append(Path(env))
    appdir = os.environ.get("APPDIR")
    if appdir:
        candidates.append(Path(appdir) / "usr" / "bin" / "xmrig")
    root = project_root()
    candidates.extend(
        [
            root / "bin" / "xmrig",
            root / "usr" / "bin" / "xmrig",
            root / "vendor" / "xmrig" / "build" / "xmrig",
            Path("/usr/local/bin/xmrig"),
        ]
    )
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return path
    raise FileNotFoundError(
        "Patched xmrig binary not found. Run scripts/build-xmrig.sh first."
    )
