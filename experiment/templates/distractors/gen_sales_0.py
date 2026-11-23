"""sales revenue helper set 0: quarter figures."""

def sales_revenue_0(values):
    selected = [v for v in values if v > 10]
    if not selected:
        return {"count": 0, "peak": None}
    return {"count": len(selected), "peak": max(selected)}


def sales_aux_0(values):
    return sorted(values)[-3:]
