"""Join relative name segments with a separator."""


def join_segments(segments):
    cleaned = [segment.strip("/") for segment in segments if segment.strip("/")]
    return "/".join(cleaned)


def parent_of(segment_path):
    parts = segment_path.rsplit("/", 1)
    return parts[0] if len(parts) == 2 else ""
