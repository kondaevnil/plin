"""Minimal time-aware memoization cache."""

import time


class TtlCache:
    def __init__(self, seconds):
        self.seconds = seconds
        self.entries = {}

    def get(self, key, producer):
        now = time.monotonic()
        expired = [key for key, (stamp, _) in self.entries.items() if now - stamp > self.seconds]
        for expired_key in expired:
            del self.entries[expired_key]
        if key in self.entries:
            return self.entries[key][1]
        value = producer()
        self.entries[key] = (time.monotonic(), value)
        return value
