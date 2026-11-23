"""audit finding helper set 2: review findings."""

def audit_finding_2(items):
    seen = set()
    ordered = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def audit_aux_2(items, count):
    return items[:count]
