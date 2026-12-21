"""Hard CPU limits for the miner process."""

from __future__ import annotations

import os


DUTY_MIN_PERCENT = 10
DUTY_MAX_PERCENT = 90


def logical_cpu_count() -> int:
    return os.cpu_count() or 1


def max_threads(cpu_count: int | None = None) -> int:
    """Return the hard cap: half of logical CPUs, integer division."""
    nproc = logical_cpu_count() if cpu_count is None else cpu_count
    if nproc < 0:
        raise ValueError("CPU count cannot be negative")
    return nproc // 2


def validate_threads(threads: int, cpu_count: int | None = None) -> int:
    nproc = logical_cpu_count() if cpu_count is None else cpu_count
    allowed = max_threads(nproc)
    if allowed < 1:
        raise ValueError(
            f"Mining needs at least 2 logical CPUs so the half-CPU cap can leave capacity free "
            f"(this machine reports {nproc})."
        )
    if not isinstance(threads, int) or isinstance(threads, bool):
        raise ValueError("Thread count must be an integer")
    if threads < 1 or threads > allowed:
        raise ValueError(
            f"Select between 1 and {allowed} threads on a {nproc}-CPU system "
            f"(hard cap is half of logical CPUs)."
        )
    return threads


def validate_duty_range(minimum: int, maximum: int) -> tuple[int, int]:
    for name, value in (("minimum", minimum), ("maximum", maximum)):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"Duty-cycle {name} must be an integer percent")
        if value < DUTY_MIN_PERCENT or value > DUTY_MAX_PERCENT:
            raise ValueError(
                f"Duty-cycle {name} must be between {DUTY_MIN_PERCENT}% and {DUTY_MAX_PERCENT}%"
            )
    if minimum > maximum:
        raise ValueError("Duty-cycle minimum cannot be greater than the maximum")
    return minimum, maximum
