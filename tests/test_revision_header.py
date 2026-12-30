"""Every response says which commit the running image was built from.

While a new version starts, Azure lets the previous one answer. A deploy reads
the `X-Revision` header to know which of the two it is talking to.
"""

import asyncio

import pytest

from oceens.main import create_app

COMMIT = "2f307b2c0ffee"


def get(app, path):
    """Send one request to `app`, and return its status and its headers."""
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
        "headers": [(b"host", b"oceens.example")],
        "client": ("testclient", 50000),
        "server": ("oceens.example", 80),
    }
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    asyncio.run(app(scope, receive, send))
    headers = {name.decode(): value.decode() for name, value in sent[0]["headers"]}
    return sent[0]["status"], headers


# A page that exists, and one that does not: the app redirects the second one.
@pytest.mark.parametrize(("path", "status"), [("/", 200), ("/no-such-page", 303)])
def test_every_response_names_the_commit_of_the_image(monkeypatch, path, status):
    monkeypatch.setenv("REVISION", COMMIT)

    answer, headers = get(create_app(), path)

    assert answer == status
    assert headers.get("x-revision") == COMMIT


def test_outside_an_image_the_commit_is_unknown(monkeypatch):
    monkeypatch.delenv("REVISION", raising=False)

    _, headers = get(create_app(), "/")

    assert headers.get("x-revision") == "unknown"
