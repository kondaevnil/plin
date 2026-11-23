"""Locate local maxima in a numeric series."""


def find_peaks(samples):
    peaks = []
    for index in range(1, len(samples) - 1):
        if samples[index - 1] < samples[index] > samples[index + 1]:
            peaks.append(index)
    return peaks


def smooth(samples, radius=1):
    smoothed = []
    for index in range(len(samples)):
        window = samples[max(0, index - radius):index + radius + 1]
        smoothed.append(sum(window) / len(window))
    return smoothed
