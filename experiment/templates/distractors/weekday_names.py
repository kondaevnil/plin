"""Weekday helpers built on datetime."""

import datetime

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def weekday_label(date_string):
    parsed = datetime.date.fromisoformat(date_string)
    return DAY_NAMES[parsed.weekday()]


def is_weekend(date_string):
    return datetime.date.fromisoformat(date_string).weekday() >= 5
