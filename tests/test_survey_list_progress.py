"""What the survey list says about a survey's summaries.

The list is rendered with the answer of `progress`, on a database in memory:
no real database, no daemon, no LLM, no web server.
"""

import pytest
from sqlmodel import Session, SQLModel, create_engine

from oceens.core.dependencies import templates
from oceens.models import Summary
from oceens.summary_progress import progress

JOBS_PER_SURVEY = 85  # assumption A of docs/design-document.md
SURVEY_ID = 1
WAITING, DONE, TIMED_OUT = 0, 200, 504


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def add_jobs(session, survey_id, status, count=JOBS_PER_SURVEY):
    session.add_all(
        Summary(survey_id=survey_id, http_status=status) for _ in range(count)
    )
    session.commit()


def survey_list(session):
    """The HTML of a list with one survey, whose summaries were asked for."""
    survey = {
        "survey_id": SURVEY_ID,
        "program_name": "MDAI5",
        "campus": "Montpellier",
        "semester": "Automne",
        "school_year": "2025-2026",
        "is_closed": True,
        "is_generating": True,
        "respondents_count": 10,
        "answers_count": 10,
        "submissions_count": 10,
    }
    return templates.env.get_template(
        "template_parts/part_show_surveys.html"
    ).render(
        surveys=[survey],
        stats_by_survey={},
        prompts=[],
        can_generate_summaries=True,
        summaries={SURVEY_ID: progress(session, SURVEY_ID)},
    )


def test_a_waiting_survey_shows_its_time_left(session):
    add_jobs(session, SURVEY_ID, WAITING)

    html = survey_list(session)

    assert "en cours : 0/85 (0 erreur(s)), encore environ 28 min" in html
    assert f'data-cost-survey="{SURVEY_ID}"' not in html  # nothing to bill yet


def test_a_long_wait_is_shown_in_hours(session):
    # A campaign evening: 10 surveys share the queue.
    for survey_id in range(SURVEY_ID, SURVEY_ID + 10):
        add_jobs(session, survey_id, WAITING)

    assert "encore environ 4 h 43" in survey_list(session)


def test_a_finished_survey_shows_no_time_left(session):
    # The jobs done have no text: the status alone says they are done.
    add_jobs(session, SURVEY_ID, DONE, count=80)
    add_jobs(session, SURVEY_ID, TIMED_OUT, count=5)

    html = survey_list(session)

    assert "terminée : 80/85 (5 erreur(s))" in html
    assert "encore environ" not in html
    assert f'data-cost-survey="{SURVEY_ID}"' in html
