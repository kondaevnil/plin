from .d_worker import submit


def handle(payload):
    """Return the submitted job ID and pass through the supplied options."""
    return submit(payload, {"priority": 1})


def choose_first(values):
    """Return the first supplied value, or None if the input is empty."""
    if not values:
        return None
    return values[0]
