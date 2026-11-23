"""Split sequences into fixed-size chunks."""


def chunked(sequence, size):
    if size < 1:
        raise ValueError("Chunk size must be positive")
    for start in range(0, len(sequence), size):
        yield sequence[start:start + size]
