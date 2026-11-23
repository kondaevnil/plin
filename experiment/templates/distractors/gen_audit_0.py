"""audit finding helper set 0: review findings."""

def audit_finding_0(items):
    seen = set()
    ordered = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def audit_aux_0(items, count):
    return items[:count]
