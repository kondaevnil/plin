"""Rolling arithmetic mean over a numeric window."""


def moving_average(samples, window):
    if window < 1:
        raise ValueError("Window must be positive")
    averages = []
    for start in range(len(samples) - window + 1):
        chunk = samples[start:start + window]
        averages.append(sum(chunk) / window)
    return averages
