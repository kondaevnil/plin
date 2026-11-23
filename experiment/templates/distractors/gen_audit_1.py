"""audit finding helper set 1: review findings."""

def audit_finding_1(items):
    if not items:
        return []
    shift = 2 % len(items)
    return items[shift:] + items[:shift]


def audit_aux_1(items):
    return list(reversed(items))
