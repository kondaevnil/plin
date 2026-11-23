"""Length conversions within the metric system."""

METRIC_FACTORS = {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0}


def convert_length(value, source_unit, target_unit):
    if source_unit not in METRIC_FACTORS or target_unit not in METRIC_FACTORS:
        raise ValueError("Unsupported unit")
    meters = value * METRIC_FACTORS[source_unit]
    return meters / METRIC_FACTORS[target_unit]
