from .b_import import import_file


def submit(payload):
    """Store a payload and return a local ID."""
    return {"id": len(payload)}


def preview(path):
    """Read records through the file importer."""
    return import_file(path)[:2]
