"""User settings validation and persistence."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlparse

from .limits import max_threads, validate_duty_range, validate_threads
from .network_policy import FORBIDDEN_HOST_MARKERS
from .paths import own_config_file, prepare_config_dir, user_config_path


@dataclass
class Settings:
    pool_url: str = ""
    wallet: str = ""
    worker: str = "easy-monero-miner"
    threads: int = 1
    duty_enabled: bool = False
    duty_min: int = 40
    duty_max: int = 60
    tls: bool = True

    def validate(self, cpu_count: int | None = None) -> "Settings":
        self.pool_url = normalize_pool_url(self.pool_url)
        self.wallet = self.wallet.strip()
        self.worker = (self.worker or "easy-monero-miner").strip()
        if not self.wallet:
            raise ValueError("Wallet address is required")
        if any(marker in self.pool_url.lower() for marker in FORBIDDEN_HOST_MARKERS):
            raise ValueError("Pool URL must be the pool you choose, not an XMRig service")
        if cpu_count is None:
            default_threads = max(1, max_threads())
        else:
            default_threads = max(1, max_threads(cpu_count))
        if self.threads is None:
            self.threads = default_threads
        self.threads = validate_threads(int(self.threads), cpu_count)
        self.duty_min, self.duty_max = validate_duty_range(int(self.duty_min), int(self.duty_max))
        self.duty_enabled = bool(self.duty_enabled)
        self.tls = bool(self.tls) or self.pool_url.startswith("stratum+ssl://")
        return self


def normalize_pool_url(pool_url: str) -> str:
    value = (pool_url or "").strip()
    if not value:
        raise ValueError("Pool URL is required")
    lowered = value.lower()
    if lowered.startswith("daemon+") or "://" in value and not (
        lowered.startswith("stratum+tcp://") or lowered.startswith("stratum+ssl://")
    ):
        raise ValueError("Pool URL must be host:port, stratum+tcp://host:port, or stratum+ssl://host:port")
    parsed_input = value
    if "://" not in parsed_input:
        parsed_input = "stratum+tcp://" + parsed_input
    parsed = urlparse(parsed_input)
    if not parsed.hostname or not parsed.port:
        raise ValueError("Pool URL must include a host and port")
    if parsed.path not in ("", "/"):
        raise ValueError("Pool URL must not include a path")
    return value


def load_settings(path: Path | None = None) -> Settings:
    target = path or user_config_path()
    if not target.is_file():
        settings = Settings()
        allowed = max_threads()
        settings.threads = allowed if allowed >= 1 else 1
        return settings
    data = json.loads(target.read_text(encoding="utf-8"))
    settings = Settings(**{k: data[k] for k in Settings.__dataclass_fields__ if k in data})
    allowed = max_threads()
    if allowed >= 1:
        settings.threads = min(max(1, int(settings.threads)), allowed)
    return settings


def save_settings(settings: Settings, path: Path | None = None) -> Path:
    target = path or user_config_path()
    if path is None:
        prepare_config_dir()
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(asdict(settings), indent=2) + "\n", encoding="utf-8")
    if path is None:
        own_config_file(target)
    return target
