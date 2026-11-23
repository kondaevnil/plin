"""score attempt helper set 2: gameplay scores."""

import datetime


def score_attempt_2(day):
    return day + datetime.timedelta(days=28)


def score_aux_2(day):
    return day.strftime("%m-%d")
