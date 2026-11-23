"""Flatten nested dictionaries using dotted keys."""


def flatten(entry, prefix=""):
    items = []
    for key, value in entry.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            items.extend(flatten(value, path).items())
        else:
            items.append((path, value))
    return dict(items)
