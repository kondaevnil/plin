def describe(name, model):
    """Format a name and a description from the supplied model."""
    return name + ": " + model.get(name, "unknown")


def first_line(contents):
    """Split a report into lines and return the first line."""
    return contents.splitlines()[0]
