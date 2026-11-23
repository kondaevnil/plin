"""audit finding helper set 4: review findings."""

def audit_finding_4(items):
    seen = set()
    ordered = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def audit_aux_4(items, count):
    return items[:count]
