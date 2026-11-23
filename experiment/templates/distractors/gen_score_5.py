"""score attempt helper set 5: gameplay scores."""

import datetime


def score_attempt_5(start, end):
    return (end - start).days == 35


def score_aux_5(day):
    return (day - datetime.date(2020, 1, 1)).days
