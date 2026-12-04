from pathlib import Path


def import_file(path):
    """Return the records in a data file."""
    stream = open(path, encoding="utf-8")
    return stream.read().splitlines()


def use_context(path):
    """Read one line with a context manager."""
    with Path(path).open(encoding="utf-8") as stream:
        return stream.readline()
