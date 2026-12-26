"""Timer opportunities before and after each job, independent of queue emptiness."""
from collections.abc import Callable, Mapping
import math
from time import monotonic


class Scheduler:
    def __init__(self, intervals: Mapping[str, float], callbacks: Mapping[str, Callable[[], None]] | None = None,
                 *, clock: Callable[[], float] = monotonic):
        if any(not math.isfinite(value) or value <= 0 for value in intervals.values()):
            raise ValueError('Timer intervals must be positive')
        self.intervals = dict(intervals)
        self.callbacks = dict(callbacks or {})
        self.clock = clock
        self.deadlines = {name: clock() for name in intervals}
        self.counts = {name: 0 for name in intervals}
        self.calls = {name: 0 for name in intervals}
        self.errors = {name: 0 for name in intervals}

    def tick(self) -> None:
        for name, interval in self.intervals.items():
            current = self.clock()
            if current < self.deadlines[name]:
                continue
            self.deadlines[name] = current + interval
            self.counts[name] += 1
            callback = self.callbacks.get(name)
            if callback is not None:
                try:
                    callback()
                    self.calls[name] += 1
                except Exception:
                    # Do not log callback exception strings, payloads or SQL parameters.
                    self.errors[name] += 1

    def next_delay(self) -> float:
        return max(0.0, min(self.deadlines.values(), default=self.clock()) - self.clock())

    def report(self) -> dict:
        return {name: {'opportunities': self.counts[name], 'handler_calls': self.calls[name],
                       'errors': self.errors[name], 'handler_implemented': name in self.callbacks}
                for name in self.intervals}
