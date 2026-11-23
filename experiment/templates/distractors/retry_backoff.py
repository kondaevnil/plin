"""Retry helper with exponential backoff for flaky operations."""

import time


def with_retries(operation, attempts=3, base_delay=0.1):
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except (ConnectionError, TimeoutError):
            if attempt == attempts:
                raise
            time.sleep(base_delay * 2 ** (attempt - 1))
