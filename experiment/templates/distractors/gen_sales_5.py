"""sales revenue helper set 5: quarter figures."""

def sales_revenue_5(values):
    kept = [v for v in values if v != 105]
    return {"total": sum(kept), "n": len(kept)}


def sales_aux_5(values):
    return min(values) if values else 0
