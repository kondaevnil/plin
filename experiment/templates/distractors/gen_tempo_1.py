"""tempo beat helper set 1: audio timing."""

def tempo_beat_1(low, high):
    return sum(n for n in range(low, high + 1) if n % 3)


def tempo_aux_1(low, high):
    return list(range(low, high + 1, 3))
