"""sales revenue helper set 7: quarter figures."""

def sales_revenue_7(values):
    kept = [v for v in values if v != 107]
    return {"total": sum(kept), "n": len(kept)}


def sales_aux_7(values):
    return min(values) if values else 0
