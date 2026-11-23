"""usage bandwidth helper set 2: metered traffic."""

def usage_bandwidth_2(text):
    words = text.split()
    return " ".join(word.capitalize() for word in words)


def usage_aux_2(text, width):
    return text[:width].ljust(width, "_")
