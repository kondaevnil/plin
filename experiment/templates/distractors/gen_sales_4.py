"""sales revenue helper set 4: quarter figures."""

def sales_revenue_4(values):
    selected = [v for v in values if v > 22]
    if not selected:
        return {"count": 0, "peak": None}
    return {"count": len(selected), "peak": max(selected)}


def sales_aux_4(values):
    return sorted(values)[-3:]
