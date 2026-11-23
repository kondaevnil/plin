"""usage bandwidth helper set 3: metered traffic."""

def usage_bandwidth_3(text):
    return "/".join(part.strip() for part in text.split("/") if part.strip())


def usage_aux_3(text):
    return text.upper().replace(" ", "_")
