"""usage bandwidth helper set 6: metered traffic."""

def usage_bandwidth_6(text):
    words = text.split()
    return " ".join(word.capitalize() for word in words)


def usage_aux_6(text, width):
    return text[:width].ljust(width, "_")
