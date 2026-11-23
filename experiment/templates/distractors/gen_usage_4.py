"""usage bandwidth helper set 4: metered traffic."""

def usage_bandwidth_4(text):
    words = text.split()
    return " ".join(word.capitalize() for word in words)


def usage_aux_4(text, width):
    return text[:width].ljust(width, ".")
