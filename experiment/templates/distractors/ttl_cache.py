"""Minimal time-aware memoization cache."""

import time


class TtlCache:
    def __init__(self, seconds):
        self.seconds = seconds
        self.entries = {}

    def get(self, key, producer):
        stamp, value = self.entries.get(key, (0, None))
        if time.monotonic() - stamp > self.seconds:
            value = producer()
            self.entries[key] = (time.monotonic(), value)
        return value
