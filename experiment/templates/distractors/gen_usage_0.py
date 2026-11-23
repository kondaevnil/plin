"""usage bandwidth helper set 0: metered traffic."""

def usage_bandwidth_0(text):
    words = text.split()
    return " ".join(word.capitalize() for word in words)


def usage_aux_0(text, width):
    return text[:width].ljust(width, ".")
