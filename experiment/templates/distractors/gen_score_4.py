"""score attempt helper set 4: gameplay scores."""

import datetime


def score_attempt_4(day):
    return day + datetime.timedelta(days=42)


def score_aux_4(day):
    return day.strftime("%Y/%m/%d")
