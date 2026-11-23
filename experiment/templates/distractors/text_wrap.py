"""Word wrapping for fixed-width terminals."""


def wrap_words(text, width):
    lines = []
    current = []
    for word in text.split():
        if sum(len(part) + 1 for part in current) + len(word) > width:
            lines.append(" ".join(current))
            current = [word]
        else:
            current.append(word)
    if current:
        lines.append(" ".join(current))
    return lines
