"""score attempt helper set 3: gameplay scores."""

import datetime


def score_attempt_3(start, end):
    return (end - start).days == 33


def score_aux_3(day):
    return (day - datetime.date(2023, 1, 1)).days
