"""An error raised in a thread names the person who opened the page.

The app runs as in production: a signed-in session, the demo data, and a local
server that stands for PostHog. The thread is made to fail, so these tests hold
even once the real error in it is fixed.
"""

import asyncio
import itertools
import json
import threading
from base64 import b64encode
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import itsdangerous
import pytest

from oceens import production_signals
from oceens.core.auth import SECRET_KEY
from oceens.core.database import create_db_and_tables
from oceens.core.seed import seed_all_if_necessary
from oceens.main import create_app
from oceens.routers import surveys

ADMIN = "arnaud.jousset@epf.fr"
MANAGER = "oceens.program.manager@epf.fr"

# The thread fails on purpose.
pytestmark = pytest.mark.filterwarnings(
    "ignore::pytest.PytestUnhandledThreadExceptionWarning"
)


class RecordingPostHog(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path.startswith("/batch"):
            self.server.received.extend(json.loads(body)["batch"])
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"status": 1}')

    def log_message(self, *args):
        pass


@pytest.fixture
def posthog_server(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), RecordingPostHog)
    server.received = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("POSTHOG_PROJECT_TOKEN", "phc_test")
    monkeypatch.setenv("POSTHOG_HOST", f"http://127.0.0.1:{server.server_address[1]}")
    monkeypatch.setenv("POSTHOG_ENVIRONMENT", "test")
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture
def app(posthog_server, monkeypatch):
    create_db_and_tables()  # in the tests' temporary folder, see conftest.py
    seed_all_if_necessary()

    # For each visit, the page reads the statistics, then the thread does.
    real_statistics = surveys.get_visualisation_context2
    calls = itertools.count(1)

    def statistics(survey_id):
        if next(calls) % 2 == 0:
            raise RuntimeError("the thread fails")
        return real_statistics(survey_id)

    monkeypatch.setattr(surveys, "get_visualisation_context2", statistics)

    app = create_app()
    app.state.production_signals = production_signals.start("oceens-test")
    signals = app.state.production_signals
    yield app
    signals.shutdown()


def open_charts(app, email):
    """Open a survey's charts page as `email`, and wait for its thread."""
    session = b64encode(json.dumps({"user": {"name": "Test", "email": email}}).encode())
    cookie = b"session=" + itsdangerous.TimestampSigner(str(SECRET_KEY)).sign(session)
    path = "/api/surveys/1/visualisation"
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", b"oceens.example"), (b"cookie", cookie)],
        "client": ("testclient", 50000),
        "server": ("oceens.example", 80),
    }
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    asyncio.run(app(scope, receive, send))
    for thread in threading.enumerate():
        if "_refresh_statistics" in thread.name:
            thread.join(timeout=10)
    return sent[0]["status"]


def who_met_the_error(app, server):
    """Send everything, and return the user each error was sent with."""
    app.state.production_signals.shutdown()
    return [e["distinct_id"] for e in server.received if e["event"] == "$exception"]


def test_two_visits_by_one_person_count_one_user(app, posthog_server):
    assert open_charts(app, ADMIN) == 200
    assert open_charts(app, ADMIN) == 200

    # Two errors, each one sent once, and one person.
    assert who_met_the_error(app, posthog_server) == [ADMIN, ADMIN]


def test_two_people_count_two_users(app, posthog_server):
    assert open_charts(app, ADMIN) == 200
    assert open_charts(app, MANAGER) == 200

    assert who_met_the_error(app, posthog_server) == [ADMIN, MANAGER]
