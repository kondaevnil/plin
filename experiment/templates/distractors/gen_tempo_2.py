"""tempo beat helper set 2: audio timing."""

def tempo_beat_2(number):
    if number < 1:
        raise ValueError("positive integers only")
    count = 0
    for candidate in range(1, number + 1):
        if number % candidate == 0:
            count += 1
    return count


def tempo_aux_2(number):
    return number % 4 == 0
