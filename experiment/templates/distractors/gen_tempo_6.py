"""tempo beat helper set 6: audio timing."""

def tempo_beat_6(number):
    if number < 1:
        raise ValueError("positive integers only")
    count = 0
    for candidate in range(1, number + 1):
        if number % candidate == 0:
            count += 1
    return count


def tempo_aux_6(number):
    return number % 2 == 0
