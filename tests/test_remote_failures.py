"""The local endpoint answers 502 when the remote proxy fails."""
import base64
import io
import json

import pytest

from src import local_ollama, secure

SECRET = base64.b64encode(b"k" * 32).decode()


@pytest.fixture(autouse=True)
def _secret(monkeypatch):
    monkeypatch.setattr(local_ollama, "SECRET", SECRET)


def test_unreachable_proxy(monkeypatch):
    monkeypatch.setattr(local_ollama, "REMOTE_URL", "http://127.0.0.1:9")
    status, body = local_ollama.forward("POST", "/api/chat", {})
    assert (status, body["code"]) == (502, "remote_unavailable")


@pytest.mark.parametrize("reply, code", [
    (b"<html>bad gateway</html>", "remote_unavailable"),
    (json.dumps(secure.encrypt_response(b"k" * 32, b"{}", b"0" * 16)).encode(),
     "remote_response_invalid"),
])
def test_invalid_reply(monkeypatch, reply, code):
    monkeypatch.setattr(local_ollama.urllib.request, "urlopen",
                        lambda *_a, **_k: io.BytesIO(reply))
    status, body = local_ollama.forward("POST", "/api/chat", {})
    assert (status, body["code"]) == (502, code)
