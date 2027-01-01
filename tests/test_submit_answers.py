"""What a student sends to a survey is saved, whatever they left empty.

The route runs on a database in memory. As in the real form, a question left
empty is not in what the student sends.
"""

import pytest
from fastapi import Request
from sqlmodel import Session, SQLModel, create_engine, select

from oceens.models import Answer, Question, Respondent, Section, Survey, User
from oceens.routers.surveys import AnswerItem, SurveySubmission, submit_reponses

SURVEY, TEMPLATE, SECTION, STUDENT = 1, 1, 1, 11
EMAIL = "oceens.student11@epf.fr"
REQUIRED, OPTIONAL, OTHER_OPTIONAL = 1, 2, 3


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Survey(survey_id=SURVEY, template_id=TEMPLATE, status=1))
        session.add(Section(section_id=SECTION, template_id=TEMPLATE))
        for question_id in (REQUIRED, OPTIONAL, OTHER_OPTIONAL):
            session.add(
                Question(
                    question_id=question_id,
                    section_id=SECTION,
                    question_type="Question_ouverte",
                    is_optional=question_id != REQUIRED,
                )
            )
        session.add(User(user_id=STUDENT, mail=EMAIL))
        session.add(Respondent(survey_id=SURVEY, user_id=STUDENT))
        session.commit()
        yield session


def send(session, *answers):
    """Send the answers as the signed-in student."""
    request = Request({"type": "http", "session": {"user": {"email": EMAIL}}})
    submission = SurveySubmission(
        answers=[AnswerItem(section_id=SECTION, **answer) for answer in answers]
    )
    return submit_reponses(request, SURVEY, submission, session)


def saved(session):
    return [
        (answer.question_id, answer.value)
        for answer in session.exec(select(Answer).order_by(Answer.answer_id))
    ]


def test_an_empty_optional_answer_keeps_the_others(session):
    send(
        session,
        {"question_id": REQUIRED, "value": "The labs"},
        {"question_id": OPTIONAL, "value": "The campus"},
        # OTHER_OPTIONAL is left empty: the form does not send it.
    )

    assert saved(session) == [(REQUIRED, "The labs"), (OPTIONAL, "The campus")]
    respondent = session.exec(select(Respondent)).one()
    assert respondent.submission_date is not None  # counted as having answered


def test_an_optional_answer_is_trimmed_for_every_module(session):
    # A question about the modules is answered once per module.
    send(
        session,
        {"question_id": OPTIONAL, "module_id": 1, "value": "  Clear  "},
        {"question_id": OPTIONAL, "module_id": 2, "value": "  Too fast  "},
        {"question_id": OTHER_OPTIONAL, "value": "Nothing"},
    )

    assert saved(session) == [
        (OPTIONAL, "Clear"),
        (OPTIONAL, "Too fast"),
        (OTHER_OPTIONAL, "Nothing"),
    ]
