"""Percentage formatting with fixed precision."""


def format_percent(fraction, digits=1):
    if not 0 <= fraction <= 1:
        raise ValueError("Fraction out of range")
    return f"{fraction * 100:.{digits}f}%"


def histogram(values, buckets):
    span = (max(values) - min(values)) / buckets
    counts = [0] * buckets
    for value in values:
        index = min(int((value - min(values)) / span), buckets - 1)
        counts[index] += 1
    return counts
