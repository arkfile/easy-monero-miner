"""Duty-cycle targeting. Mining time wanders between the selected min and max."""

from __future__ import annotations

import math

from .limits import validate_duty_range


class DutyCycle:
    def __init__(self, enabled: bool, minimum: int, maximum: int) -> None:
        self.enabled = bool(enabled)
        self.minimum, self.maximum = validate_duty_range(int(minimum), int(maximum))
        self._phase = 0.0

    def next_target(self) -> int:
        if not self.enabled:
            return 100
        if self.minimum == self.maximum:
            return self.minimum
        self._phase += 0.35
        wave = 0.5 + 0.5 * math.sin(self._phase)
        span = self.maximum - self.minimum
        return int(round(self.minimum + span * wave))

    def slice_plan(self, period_ms: int = 1000) -> tuple[int, int, int]:
        """Return (target_percent, mine_ms, pause_ms) for one duty period."""
        target = self.next_target()
        if not self.enabled or target >= 100:
            return 100, period_ms, 0
        mine_ms = max(1, int(round(period_ms * (target / 100.0))))
        pause_ms = max(0, period_ms - mine_ms)
        return target, mine_ms, pause_ms
