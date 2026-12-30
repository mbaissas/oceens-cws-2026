"""The `summaries` queue, turned into a survey's progress and time left."""

from dataclasses import dataclass

from sqlmodel import func, select

from oceens.models import Summary

# Typical time for one job: assumption B of docs/design-document.md.
SECONDS_PER_JOB = 20

# `Summary.http_status` holds the state of a job: waiting for the daemon, or
# done. Any other status is an error, and the daemon never retries it.
_WAITING = 0
_DONE = 200


@dataclass(frozen=True)
class SurveyProgress:
    """What a page gets back about a survey's summaries."""

    done: int
    errors: int
    total: int
    finished: bool
    estimated_seconds_left: int


def progress(session, survey_id):
    """Count the summaries of `survey_id` and estimate the time left.

    The counts are the survey's own. The estimate counts the waiting jobs of
    every survey: the daemon takes them from one shared queue, so a survey may
    wait behind all the others. A survey with no waiting job of its own has no
    time left.
    """
    jobs_by_status = dict(
        session.exec(
            select(Summary.http_status, func.count(Summary.summary_id))
            .where(Summary.survey_id == survey_id)
            .group_by(Summary.http_status)
        ).all()
    )
    total = sum(jobs_by_status.values())
    done = jobs_by_status.get(_DONE, 0)
    waiting = jobs_by_status.get(_WAITING, 0)

    # This second query is needed: `waiting` holds this survey's jobs only, and
    # the jobs of the other surveys wait in the same queue.
    queue_waiting = 0
    if waiting > 0:
        queue_waiting = session.exec(
            select(func.count(Summary.summary_id)).where(
                Summary.http_status == _WAITING
            )
        ).one()

    return SurveyProgress(
        done=done,
        errors=total - done - waiting,
        total=total,
        finished=total > 0 and waiting == 0,
        estimated_seconds_left=queue_waiting * SECONDS_PER_JOB,
    )
