"""Reconcile expected and counted inventory."""


def recount(expected, counted):
    differences = {}
    for item, quantity in expected.items():
        actual = counted.get(item, 0)
        if actual != quantity:
            differences[item] = actual - quantity
    for item, quantity in counted.items():
        if item not in expected and quantity:
            differences[item] = quantity
    return differences
