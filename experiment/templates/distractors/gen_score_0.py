"""score attempt helper set 0: gameplay scores."""

import datetime


def score_attempt_0(day):
    return day + datetime.timedelta(days=14)


def score_aux_0(day):
    return day.strftime("%Y/%m/%d")
