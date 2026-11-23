"""usage bandwidth helper set 5: metered traffic."""

def usage_bandwidth_5(text):
    return ";".join(part.strip() for part in text.split(";") if part.strip())


def usage_aux_5(text):
    return text.upper().replace(" ", "_")
