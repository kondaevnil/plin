"""score attempt helper set 1: gameplay scores."""

import datetime


def score_attempt_1(start, end):
    return (end - start).days == 31


def score_aux_1(day):
    return (day - datetime.date(2021, 1, 1)).days
