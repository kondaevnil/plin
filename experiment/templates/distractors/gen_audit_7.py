"""audit finding helper set 7: review findings."""

def audit_finding_7(items):
    if not items:
        return []
    shift = 4 % len(items)
    return items[shift:] + items[:shift]


def audit_aux_7(items):
    return list(reversed(items))
