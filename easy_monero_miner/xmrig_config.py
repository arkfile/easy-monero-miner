"""Generate a single-pool XMRig config with HTTP and donations disabled."""

from __future__ import annotations

import json
from pathlib import Path

from .paths import own_config_file, prepare_config_dir, privileged_boost, xmrig_config_path
from .settings import Settings


def pool_endpoint(settings: Settings) -> tuple[str, bool]:
    url = settings.pool_url
    tls = settings.tls
    for prefix in ("stratum+ssl://", "stratum+tcp://"):
        if url.lower().startswith(prefix):
            url = url[len(prefix) :]
            tls = prefix.startswith("stratum+ssl://") or tls
            break
    return url, tls


def build_xmrig_config(settings: Settings, *, randomx_mode: str = "auto") -> dict:
    settings.validate()
    url, tls = pool_endpoint(settings)
    boost = privileged_boost()
    return {
        "autosave": False,
        "background": False,
        "colors": False,
        "title": False,
        "watch": False,
        "dmi": False,
        "syslog": False,
        "print-time": 2,
        "health-print-time": 0,
        "donate-level": 0,
        "donate-over-proxy": 0,
        "retries": 5,
        "retry-pause": 5,
        "pause-on-battery": False,
        "pause-on-active": False,
        "http": {
            "enabled": False,
            "host": "127.0.0.1",
            "port": 0,
            "access-token": None,
            "restricted": True,
        },
        "api": {"id": None, "worker-id": None},
        "cpu": {
            "enabled": True,
            "huge-pages": True,
            "huge-pages-jit": False,
            "hw-aes": None,
            "priority": 1,
            "memory-pool": False,
            "yield": True,
            "max-threads-hint": 50,
            "asm": True,
        },
        "randomx": {
            "init": -1,
            "mode": randomx_mode,
            "1gb-pages": False,
            "numa": True,
            "rdmsr": boost,
            "wrmsr": boost,
        },
        "opencl": {"enabled": False},
        "cuda": {"enabled": False},
        "pools": [
            {
                "algo": None,
                "coin": "monero",
                "url": url,
                "user": settings.wallet,
                "pass": settings.worker,
                "rig-id": None,
                "nicehash": False,
                "keepalive": True,
                "enabled": True,
                "tls": tls,
                "daemon": False,
                "socks5": None,
                "self-select": None,
            }
        ],
    }


def write_xmrig_config(settings: Settings, path: Path, *, randomx_mode: str = "auto") -> Path:
    if path == xmrig_config_path():
        prepare_config_dir()
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(build_xmrig_config(settings, randomx_mode=randomx_mode), indent=2) + "\n", encoding="utf-8")
    if path == xmrig_config_path():
        own_config_file(path)
    return path


def assert_single_pool_config(config: dict) -> None:
    pools = config.get("pools")
    if not isinstance(pools, list) or len(pools) != 1:
        raise AssertionError("XMRig config must contain exactly one pool")
    http = config.get("http") or {}
    if http.get("enabled"):
        raise AssertionError("HTTP API must stay disabled so the miner does not listen")
    if config.get("donate-level") != 0:
        raise AssertionError("donate-level must be 0")
    if config.get("opencl", {}).get("enabled") or config.get("cuda", {}).get("enabled"):
        raise AssertionError("GPU backends must stay disabled")
