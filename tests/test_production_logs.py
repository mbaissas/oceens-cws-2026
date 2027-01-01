"""The logs reach PostHog even when the network has dropped an idle connection.

A local server stands for PostHog. Like PostHog, it keeps its connections open,
so a client that wants to reuse one can.
"""

import logging
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from oceens import production_signals


class KeepAlivePostHog(BaseHTTPRequestHandler):
    """Records, for each batch of logs, the connection it came through."""

    protocol_version = "HTTP/1.1"  # connections stay open between two requests

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()
        if self.path == production_signals.LOGS_PATH:
            self.server.connections.append(self.client_address)

    def log_message(self, *args):
        pass


@pytest.fixture
def posthog_server(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), KeepAlivePostHog)
    server.daemon_threads = True
    server.connections = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("POSTHOG_PROJECT_TOKEN", "phc_test")
    monkeypatch.setenv("POSTHOG_HOST", f"http://127.0.0.1:{server.server_address[1]}")
    monkeypatch.setenv("POSTHOG_ENVIRONMENT", "test")
    # The test does not wait 5 s for each batch.
    monkeypatch.setattr(
        production_signals, "LOGS_DELAY_MILLIS", 50, raising=False
    )
    yield server
    server.shutdown()
    server.server_close()


def send_a_batch(server):
    """Log one line, and wait until the server has received it."""
    expected = len(server.connections) + 1
    logging.getLogger("oceens.test").warning("batch %s", expected)
    deadline = time.monotonic() + 10
    while len(server.connections) < expected:
        assert time.monotonic() < deadline, "the batch never arrived"
        time.sleep(0.01)


def test_each_batch_of_logs_opens_its_own_connection(posthog_server):
    # A connection kept for the next batch may be dead by then: the network can
    # drop it while it is idle, without a word. That batch would be lost.
    signals = production_signals.start("oceens-test")
    try:
        send_a_batch(posthog_server)
        send_a_batch(posthog_server)
    finally:
        signals.shutdown()

    first, second = posthog_server.connections[:2]
    assert first != second
