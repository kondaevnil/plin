"""audit finding helper set 6: review findings."""

def audit_finding_6(items):
    seen = set()
    ordered = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def audit_aux_6(items, count):
    return items[:count]
