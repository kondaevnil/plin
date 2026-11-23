"""tempo beat helper set 7: audio timing."""

def tempo_beat_7(low, high):
    return sum(n for n in range(low, high + 1) if n % 3)


def tempo_aux_7(low, high):
    return list(range(low, high + 1, 3))
