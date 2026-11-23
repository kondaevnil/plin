"""tempo beat helper set 5: audio timing."""

def tempo_beat_5(low, high):
    return sum(n for n in range(low, high + 1) if n % 7)


def tempo_aux_5(low, high):
    return list(range(low, high + 1, 4))
