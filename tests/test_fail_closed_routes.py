"""No request outside the supported routes may leave the client."""
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from src import local_ollama

PHI = "Paciente: Maria Garcia"
CHAT = {"model": "m", "messages": [{"role": "user", "content": PHI}]}


class _Anon:
    def reset(self):
        pass

    def anonymize(self, text):
        return "[NOMBRE_1]"

    def deanonymize(self, text):
        return text


@pytest.fixture()
def endpoint(monkeypatch):
    sent = []

    def fake_forward(method, path, body=None):
        sent.append((method, path, body))
        return 200, {"message": {"role": "assistant", "content": "ok"}}

    monkeypatch.setattr(local_ollama, "forward", fake_forward)
    monkeypatch.setattr(local_ollama, "get_anonymizer", lambda: _Anon())
    monkeypatch.setattr(local_ollama, "DEFAULT_MODEL", "m")
    server = ThreadingHTTPServer(("127.0.0.1", 0), local_ollama.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", sent
    server.shutdown()


def _call(url, body=None, headers=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code


@pytest.mark.parametrize("path", [
    "/api/chat/", "/api/chat?x=1", "/v1/chat/completions?api-version=1",
    "/v1/responses", "/v1/messages", "/api/unknown",
])
def test_unsupported_post_routes_never_forwarded(endpoint, path):
    base, sent = endpoint
    assert _call(base + path, CHAT) == 404
    assert sent == []


def test_show_with_text_never_forwarded(endpoint):
    base, sent = endpoint
    assert _call(base + "/api/show", CHAT) == 422
    assert _call(base + "/api/show", {"model": PHI}) == 422
    assert sent == []
    assert _call(base + "/api/show", {"model": "m"}) == 200


def test_unknown_get_never_forwarded(endpoint):
    base, sent = endpoint
    assert _call(base + "/api/chat?prompt=Maria") == 404
    assert sent == []


@pytest.mark.parametrize("host", ["evil.example", "evil.example:11434"])
def test_foreign_host_rejected(endpoint, host):
    base, sent = endpoint
    assert _call(base + "/api/chat", CHAT, {"Host": host}) == 403
    assert _call(base + "/api/tags", None, {"Host": host}) == 403
    assert sent == []


@pytest.mark.parametrize("host", ["localhost:11434", "127.0.0.1:11434", "[::1]:11434"])
def test_supported_route_still_works(endpoint, host):
    base, sent = endpoint
    assert _call(base + "/api/chat", CHAT, {"Host": host}) == 200
    assert PHI not in json.dumps(sent)
