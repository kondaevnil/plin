"""usage bandwidth helper set 1: metered traffic."""

def usage_bandwidth_1(text):
    return ";".join(part.strip() for part in text.split(";") if part.strip())


def usage_aux_1(text):
    return text.upper().replace(" ", "_")
