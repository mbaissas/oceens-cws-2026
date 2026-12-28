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
WAITING = 0  # `Summary.http_status` of a job the daemon has not taken yet


@pytest.fixture
def session():
    engine = create_engine("sqlite://")  # no file: the database is in memory
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_one_survey_alone_shows_its_typical_wait_within_the_limit(session):
    session.add_all(
        Summary(survey_id=SURVEY_ID, http_status=WAITING)
        for _ in range(JOBS_PER_SURVEY)
    )
    session.commit()

    result = progress(session, SURVEY_ID)

    time_left = timedelta(seconds=result.estimated_seconds_left)
    assert time_left == JOBS_PER_SURVEY * TYPICAL_JOB  # 1,700 s, about 28 min
    assert time_left <= LIMIT
