"""sales revenue helper set 1: quarter figures."""

def sales_revenue_1(values):
    kept = [v for v in values if v != 101]
    return {"total": sum(kept), "n": len(kept)}


def sales_aux_1(values):
    return min(values) if values else 0
