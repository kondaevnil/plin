"""Semantic version parsing and ordering."""


def parse_version(text):
    parts = text.split(".")
    if len(parts) != 3:
        raise ValueError(f"Expected major.minor.patch: {text!r}")
    return tuple(int(part) for part in parts)


def is_newer(candidate, baseline):
    return parse_version(candidate) > parse_version(baseline)
