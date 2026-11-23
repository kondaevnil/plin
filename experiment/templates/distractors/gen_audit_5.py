"""audit finding helper set 5: review findings."""

def audit_finding_5(items):
    if not items:
        return []
    shift = 2 % len(items)
    return items[shift:] + items[:shift]


def audit_aux_5(items):
    return list(reversed(items))
