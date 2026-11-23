"""Summarize additions and removals between sequences."""

import difflib


def summarize_change(before, after):
    delta = difflib.unified_diff(before, after, lineterm="")
    added = removed = 0
    for line in delta:
        if line.startswith("+") and not line.startswith("+++"):
            added += 1
        elif line.startswith("-") and not line.startswith("---"):
            removed += 1
    return {"added": added, "removed": removed}
