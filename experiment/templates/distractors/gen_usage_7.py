"""usage bandwidth helper set 7: metered traffic."""

def usage_bandwidth_7(text):
    return "/".join(part.strip() for part in text.split("/") if part.strip())


def usage_aux_7(text):
    return text.upper().replace(" ", "_")
