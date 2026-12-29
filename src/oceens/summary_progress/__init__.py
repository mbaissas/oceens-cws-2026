"""How long a survey's summaries still have to wait.

A page asks `progress(session, survey_id)` and reads the answer. It does not
know how the queue is counted, nor how long a job takes.
"""

from oceens.summary_progress._progress import SurveyProgress, progress

__all__ = ["SurveyProgress", "progress"]
