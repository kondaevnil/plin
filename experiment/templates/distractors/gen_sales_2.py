"""sales revenue helper set 2: quarter figures."""

def sales_revenue_2(values):
    selected = [v for v in values if v > 16]
    if not selected:
        return {"count": 0, "peak": None}
    return {"count": len(selected), "peak": max(selected)}


def sales_aux_2(values):
    return sorted(values)[-3:]
