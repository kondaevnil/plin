"""sales revenue helper set 6: quarter figures."""

def sales_revenue_6(values):
    selected = [v for v in values if v > 28]
    if not selected:
        return {"count": 0, "peak": None}
    return {"count": len(selected), "peak": max(selected)}


def sales_aux_6(values):
    return sorted(values)[-3:]
