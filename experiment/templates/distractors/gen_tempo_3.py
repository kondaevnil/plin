"""tempo beat helper set 3: audio timing."""

def tempo_beat_3(low, high):
    return sum(n for n in range(low, high + 1) if n % 5)


def tempo_aux_3(low, high):
    return list(range(low, high + 1, 2))
