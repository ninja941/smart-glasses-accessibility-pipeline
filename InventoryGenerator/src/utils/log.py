"""Timestamped stdout logging for long-running pipeline steps."""

from __future__ import annotations

import time
from datetime import datetime


def log(message: str) -> None:
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {message}", flush=True)


class log_step:
    """Log start/end of a step with elapsed time."""

    def __init__(self, label: str):
        self.label = label
        self._start = 0.0

    def __enter__(self) -> log_step:
        self._start = time.monotonic()
        log(f"{self.label} — started")
        return self

    def __exit__(self, *_args: object) -> None:
        elapsed = time.monotonic() - self._start
        log(f"{self.label} — done ({elapsed:.1f}s)")
