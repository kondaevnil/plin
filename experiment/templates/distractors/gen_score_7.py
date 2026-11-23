"""score attempt helper set 7: gameplay scores."""

import datetime


def score_attempt_7(start, end):
    return (end - start).days == 37


def score_aux_7(day):
    return (day - datetime.date(2022, 1, 1)).days
