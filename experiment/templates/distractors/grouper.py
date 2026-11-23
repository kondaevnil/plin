"""Group items by a computed key preserving insertion order."""

from collections import OrderedDict


def group_by(items, key_function):
    groups = OrderedDict()
    for item in items:
        groups.setdefault(key_function(item), []).append(item)
    return groups
