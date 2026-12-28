"""The `summaries` queue, turned into an estimated time left."""

from dataclasses import dataclass

from sqlmodel import func, select

from oceens.models import Summary

# Typical time for one job: assumption B of docs/design-document.md.
SECONDS_PER_JOB = 20

# `Summary.http_status` of a job the daemon has not taken yet.
_WAITING = 0


@dataclass(frozen=True)
class SurveyProgress:
    """What a page gets back about a survey's summaries."""

    estimated_seconds_left: int


def progress(session, survey_id):
    """Estimate the time left before the summaries of `survey_id` are ready.

    The estimate counts the waiting jobs of every survey: the daemon takes
    them from one shared queue, so a survey may wait behind all the others.
    """
    waiting_jobs = session.exec(
        select(func.count(Summary.summary_id)).where(Summary.http_status == _WAITING)
    ).one()

    return SurveyProgress(estimated_seconds_left=waiting_jobs * SECONDS_PER_JOB)
