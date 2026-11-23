"""Select the k largest items with stable ordering."""


def top_k(items, count, weight):
    if count < 0:
        raise ValueError("Count must be nonnegative")
    ranked = sorted(items, key=weight, reverse=True)
    return ranked[:count]
