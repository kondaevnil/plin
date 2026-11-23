"""Percentage formatting with fixed precision."""


def format_percent(fraction, digits=1):
    if not 0 <= fraction <= 1:
        raise ValueError("Fraction out of range")
    return f"{fraction * 100:.{digits}f}%"


def histogram(values, buckets):
    if buckets < 1:
        raise ValueError("Bucket count must be positive")
    values = tuple(values)
    counts = [0] * buckets
    if not values:
        return counts
    low = min(values)
    span = max(values) - low
    if span == 0:
        counts[0] = len(values)
        return counts
    for value in values:
        index = min(int((value - low) / span * buckets), buckets - 1)
        counts[index] += 1
    return counts
