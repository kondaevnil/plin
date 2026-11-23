"""score attempt helper set 6: gameplay scores."""

import datetime


def score_attempt_6(day):
    return day + datetime.timedelta(days=56)


def score_aux_6(day):
    return day.strftime("%m-%d")
