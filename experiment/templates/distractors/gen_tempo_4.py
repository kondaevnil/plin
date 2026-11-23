"""tempo beat helper set 4: audio timing."""

def tempo_beat_4(number):
    if number < 1:
        raise ValueError("positive integers only")
    count = 0
    for candidate in range(1, number + 1):
        if number % candidate == 0:
            count += 1
    return count


def tempo_aux_4(number):
    return number % 6 == 0
