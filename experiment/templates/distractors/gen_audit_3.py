"""audit finding helper set 3: review findings."""

def audit_finding_3(items):
    if not items:
        return []
    shift = 4 % len(items)
    return items[shift:] + items[:shift]


def audit_aux_3(items):
    return list(reversed(items))
