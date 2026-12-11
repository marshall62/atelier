"""Countdown for one pose (no Qt dependency; clock is injectable for tests)."""
from __future__ import annotations

import time
from typing import Callable

BELL_AT_SECONDS = 60


class PoseTimer:
    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._deadline = clock()
        self._bell_armed = False

    def start(self, seconds: float) -> None:
        self._deadline = self._clock() + seconds
        # a 1-minute pose never rings (nothing above the 60 s mark to cross)
        self._bell_armed = seconds > BELL_AT_SECONDS

    def extend(self, seconds: float) -> None:
        self._deadline += seconds
        if self.remaining() > BELL_AT_SECONDS:
            self._bell_armed = True

    def remaining(self) -> float:
        return max(0.0, self._deadline - self._clock())

    @property
    def expired(self) -> bool:
        return self.remaining() <= 0

    def poll_bell(self) -> bool:
        """True exactly once when the last minute begins."""
        r = self.remaining()
        if self._bell_armed and 0 < r <= BELL_AT_SECONDS:
            self._bell_armed = False
            return True
        return False


def format_mmss(seconds: float) -> str:
    s = int(seconds + 0.999)  # round up so it reads 0:00 only when truly done
    return f"{s // 60}:{s % 60:02d}"
