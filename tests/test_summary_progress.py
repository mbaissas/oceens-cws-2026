"""The number of the Design Document (docs/design-document.md), held by a test.

The test asks `progress` the way a page does. The fake is a small database in
memory, passed in as the session: no real database, no daemon, no LLM.
"""

from datetime import timedelta

import pytest
from sqlmodel import Session, SQLModel, create_engine

from oceens.models import Summary
from oceens.summary_progress import progress

# The numbers are written here again, not imported from the module: the test
# must fail if the module's own number changes.
JOBS_PER_SURVEY = 85  # assumption A
TYPICAL_JOB = timedelta(seconds=20)  # assumption B
LIMIT = timedelta(hours=1, minutes=30)  # assumption D, the requirement

SURVEY_ID = 1
OTHER_SURVEY_ID = 2
WAITING = 0  # `Summary.http_status` of a job the daemon has not taken yet
DONE = 200
TIMED_OUT = 504  # any status other than waiting or done is an error


@pytest.fixture
def session():
    engine = create_engine("sqlite://")  # no file: the database is in memory
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def add_jobs(session, survey_id, status, count=JOBS_PER_SURVEY):
    session.add_all(
        Summary(survey_id=survey_id, http_status=status)
        for _ in range(count)
    )
    session.commit()


def test_one_survey_alone_shows_its_typical_wait_within_the_limit(session):
    add_jobs(session, SURVEY_ID, WAITING)

    result = progress(session, SURVEY_ID)

    time_left = timedelta(seconds=result.estimated_seconds_left)
    assert time_left == JOBS_PER_SURVEY * TYPICAL_JOB  # 1,700 s, about 28 min
    assert time_left <= LIMIT


def test_the_estimate_counts_the_waiting_jobs_of_every_survey(session):
    # The daemon takes jobs from one shared queue, whatever the survey: this
    # survey may wait behind the other one.
    add_jobs(session, SURVEY_ID, WAITING)
    add_jobs(session, OTHER_SURVEY_ID, WAITING)

    result = progress(session, SURVEY_ID)

    time_left = timedelta(seconds=result.estimated_seconds_left)
    assert time_left == 2 * JOBS_PER_SURVEY * TYPICAL_JOB  # 3,400 s, about 57 min


def test_a_finished_survey_has_no_time_left_even_if_another_one_waits(session):
    add_jobs(session, SURVEY_ID, DONE)
    add_jobs(session, OTHER_SURVEY_ID, WAITING)

    result = progress(session, SURVEY_ID)

    assert timedelta(seconds=result.estimated_seconds_left) == timedelta(0)


def test_a_survey_in_progress_counts_its_own_jobs_only(session):
    add_jobs(session, SURVEY_ID, DONE, count=70)
    add_jobs(session, SURVEY_ID, TIMED_OUT, count=5)
    add_jobs(session, SURVEY_ID, WAITING, count=10)
    add_jobs(session, OTHER_SURVEY_ID, DONE)

    result = progress(session, SURVEY_ID)

    assert (result.done, result.errors, result.total) == (70, 5, 85)
    assert not result.finished


def test_a_survey_is_finished_even_if_some_jobs_failed(session):
    # The daemon never retries a failed job: nothing is left to wait for.
    add_jobs(session, SURVEY_ID, DONE, count=80)
    add_jobs(session, SURVEY_ID, TIMED_OUT, count=5)

    result = progress(session, SURVEY_ID)

    assert (result.done, result.errors, result.total) == (80, 5, 85)
    assert result.finished


def test_a_survey_with_no_job_is_not_finished(session):
    result = progress(session, SURVEY_ID)

    assert (result.done, result.errors, result.total) == (0, 0, 0)
    assert not result.finished
