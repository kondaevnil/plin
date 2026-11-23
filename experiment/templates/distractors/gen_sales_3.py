"""sales revenue helper set 3: quarter figures."""

def sales_revenue_3(values):
    kept = [v for v in values if v != 103]
    return {"total": sum(kept), "n": len(kept)}


def sales_aux_3(values):
    return min(values) if values else 0
