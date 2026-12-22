"""Start, pause, and stop the patched XMRig process."""

from __future__ import annotations

import os
import pty
import re
import select
import signal
import subprocess
import threading
import time
from collections import deque
from pathlib import Path

from .duty import DutyCycle, random_period_ms
from .paths import find_xmrig, xmrig_config_path
from .settings import Settings
from .xmrig_config import write_xmrig_config


HASHRATE_RE = re.compile(
    r"speed\s+\S+\s+([0-9.]+|n/a)\s+([0-9.]+|n/a)\s+([0-9.]+|n/a)\s+([kM]?H/s)",
    re.IGNORECASE,
)
ACCEPTED_RE = re.compile(r"accepted\s+\((\d+)/(\d+)\)", re.IGNORECASE)


def is_hidden_log_line(line: str) -> bool:
    """Hide duty-cycle pause/resume chatter from the GUI log."""
    text = line.strip().lower()
    if text in {"p", "r"}:
        return True
    if "paused" in text and "resume" in text:
        return True
    if "resumed" in text and "miner" in text:
        return True
    return False


class MinerSupervisor:
    def __init__(self) -> None:
        self._proc: subprocess.Popen[bytes] | None = None
        self._master_fd: int | None = None
        self._reader: threading.Thread | None = None
        self._duty_thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self.log_lines: deque[str] = deque(maxlen=400)
        self.hashrate = "n/a"
        self.accepted = 0
        self.rejected = 0
        self.status = "stopped"
        self.current_duty = 100
        self.pid: int | None = None

    @property
    def running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def start(self, settings: Settings, *, randomx_mode: str = "auto", xmrig_path: Path | None = None) -> None:
        if self.running:
            raise RuntimeError("Miner is already running")
        settings.validate()
        binary = xmrig_path or find_xmrig()
        config_path = write_xmrig_config(settings, xmrig_config_path(), randomx_mode=randomx_mode)
        master_fd, slave_fd = pty.openpty()
        self._stop.clear()
        self.log_lines.clear()
        self.hashrate = "n/a"
        self.accepted = 0
        self.rejected = 0
        self.current_duty = 100 if not settings.duty_enabled else settings.duty_min
        self.status = "mining"
        self._wallet = settings.wallet
        self._worker = settings.worker
        self._proc = subprocess.Popen(
            [
                str(binary),
                "--config",
                str(config_path),
                "--no-color",
                "--threads",
                str(settings.threads),
                "--donate-level",
                "0",
            ],
            stdin=slave_fd,
            stdout=slave_fd,
            stderr=slave_fd,
            close_fds=True,
            start_new_session=True,
        )
        os.close(slave_fd)
        self._master_fd = master_fd
        self.pid = self._proc.pid
        self._reader = threading.Thread(target=self._read_output, name="xmrig-reader", daemon=True)
        self._reader.start()
        self._duty_thread = threading.Thread(
            target=self._run_duty_cycle,
            args=(settings,),
            name="xmrig-duty",
            daemon=True,
        )
        self._duty_thread.start()

    def stop(self) -> None:
        self._stop.set()
        proc = self._proc
        if proc and proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait(timeout=3)
        if self._master_fd is not None:
            try:
                os.close(self._master_fd)
            except OSError:
                pass
        self._master_fd = None
        self._proc = None
        self.pid = None
        self.status = "stopped"
        self.hashrate = "n/a"

    def _send_command(self, command: bytes) -> None:
        fd = self._master_fd
        if fd is None:
            return
        try:
            os.write(fd, command)
        except OSError:
            pass

    def _read_output(self) -> None:
        fd = self._master_fd
        if fd is None:
            return
        buffer = ""
        while not self._stop.is_set():
            try:
                ready, _, _ = select.select([fd], [], [], 0.25)
            except (OSError, ValueError):
                break
            if not ready:
                if self._proc and self._proc.poll() is not None:
                    break
                continue
            try:
                chunk = os.read(fd, 4096)
            except OSError:
                break
            if not chunk:
                break
            buffer += chunk.decode("utf-8", errors="replace")
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                self._handle_line(line.replace("\r", "").strip())

    def _handle_line(self, line: str) -> None:
        if not line:
            return
        if not is_hidden_log_line(line):
            with self._lock:
                self.log_lines.append(self._redact(line))
        match = HASHRATE_RE.search(line)
        if match:
            short, medium, _long, unit = match.groups()
            value = medium if medium != "n/a" else short
            self.hashrate = f"{value} {unit}"
        accepted = ACCEPTED_RE.search(line)
        if accepted:
            self.accepted = int(accepted.group(1))
            total = int(accepted.group(2))
            self.rejected = max(0, total - self.accepted)

    def _redact(self, line: str) -> str:
        redacted = line
        for secret, label in ((getattr(self, "_wallet", ""), "[wallet]"), (getattr(self, "_worker", ""), "[worker]")):
            if secret:
                redacted = redacted.replace(secret, label)
        return redacted

    def _run_duty_cycle(self, settings: Settings) -> None:
        cycle = DutyCycle(settings.duty_enabled, settings.duty_min, settings.duty_max)
        if not settings.duty_enabled:
            self.current_duty = 100
            return
        # Give RandomX a moment to initialize before the first pause.
        if self._stop.wait(3.0):
            return
        while not self._stop.is_set() and self.running:
            target, mine_ms, pause_ms = cycle.slice_plan(random_period_ms())
            self.current_duty = target
            self._send_command(b"r")
            if self._stop.wait(mine_ms / 1000.0):
                break
            if pause_ms:
                self._send_command(b"p")
                if self._stop.wait(pause_ms / 1000.0):
                    break
        if self.running:
            self._send_command(b"r")
