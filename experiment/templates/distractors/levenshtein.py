"""Edit distance between two strings."""


def edit_distance(left, right):
    previous = list(range(len(right) + 1))
    for left_index, left_char in enumerate(left, 1):
        current = [left_index]
        for right_index, right_char in enumerate(right, 1):
            substitution = previous[right_index - 1] + (left_char != right_char)
            current.append(min(previous[right_index] + 1,
                               current[-1] + 1, substitution))
        previous = current
    return previous[-1]
