import logging
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import SAMPLES, TITLE, create_app
from app.engine.providers import GEMINI_URL
from app.engine.groq import ENDPOINT, EXPECTED


CHAT = "/v1/chat/completions"
TOOL = "/v1/tools/resolve"
REGION = "IN-DPDP"
SUBJECT = "synthetic-test"
BASE = {"X-User-Id": SUBJECT, "X-Region-Policy": REGION, "X-Consent-Purpose": "demo"}
KEY = "fixture-session-credential"


@pytest.fixture
def console(monkeypatch):
    for name in ("GEMINI_API_KEY", "GROQ_API_KEY", "VERCEL"):
        monkeypatch.delenv(name, raising=False)
    spy = AsyncMock()
    monkeypatch.setattr(httpx.AsyncClient, "post", spy)
    with TestClient(create_app(mode="regex")) as client:
        yield client, spy


def run(client, provider="gemini", secret=KEY, text=SAMPLES[REGION]):
    headers = {**BASE, "X-Upstream-Provider": provider}
    if secret:
        headers["X-Upstream-Api-Key"] = secret
    return client.post(
        CHAT,
        headers=headers,
        json={"model": provider, "messages": [{"role": "user", "content": text}]},
    )


def gemini_response():
    return httpx.Response(
        200,
        json={
            "candidates": [
                {
                    "finishReason": "STOP",
                    "content": {
                        "parts": [
                            {"text": "omit", "thought": True},
                            {"text": "Received "},
                            {"text": "<PAN_1>"},
                        ]
                    },
                }
            ]
        },
    )


def test_gemini_byok(console, caplog, monkeypatch):
    client, spy = console
    spy.return_value = gemini_response()
    monkeypatch.setenv("GEMINI_API_KEY", "environment-fallback")
    with caplog.at_level(logging.DEBUG):
        reply = run(client)
        audit = client.get("/v1/audit/logs")
    assert reply.status_code == 200
    assert spy.await_args.args == (GEMINI_URL,)
    params = spy.await_args.kwargs
    assert params["headers"] == {"x-goog-api-key": KEY}
    assert params["json"]["contents"] == [
        {"role": "user", "parts": [{"text": EXPECTED[REGION]}]}
    ]
    assert KEY not in str(params["json"])
    assert reply.json()["choices"][0]["message"]["content"] == "Received ABCPD1234K"
    assert reply.json()["shieldproxy"]["verified_sample"]
    assert KEY not in reply.text + audit.text + caplog.text + str(
        client.app.state.vault.memory
    )
    assert "ABCPD1234K" not in audit.text + caplog.text + str(params)
    assert run(client, secret="").status_code == 200
    assert spy.await_args.kwargs["headers"]["x-goog-api-key"] == "environment-fallback"


def test_gemini_multiturn(console):
    client, spy = console
    spy.return_value = gemini_response()
    messages = [
        {"role": role, "content": "ABCPD1234K"}
        for role in ("system", "user", "assistant", "user")
    ]
    result = client.post(
        CHAT,
        headers={**BASE, "X-Upstream-Api-Key": KEY},
        json={
            "model": "gemini",
            "messages": messages,
            "temperature": 0.4,
            "max_tokens": 300,
        },
    )
    assert result.status_code == 200
    body = spy.await_args.kwargs["json"]
    assert body["systemInstruction"]["parts"][-1] == {"text": "<PAN_1>"}
    assert [x["role"] for x in body["contents"]] == ["user", "model", "user"]
    assert body["generationConfig"] == {"temperature": 0.4, "maxOutputTokens": 300}
    assert "ABCPD1234K" not in str(body)


def test_groq_chat(console):
    client, spy = console
    spy.return_value = httpx.Response(
        200, json={"choices": [{"message": {"content": "<UPI_1>"}}]}
    )
    reply = run(client, "groq")
    assert spy.await_args.args == (ENDPOINT,)
    assert spy.await_args.kwargs["headers"] == {"Authorization": "Bearer " + KEY}
    assert spy.await_args.kwargs["json"]["messages"][-1]["content"] == EXPECTED[REGION]
    assert reply.json()["choices"][0]["message"]["content"] == "demo@okbank"


@pytest.mark.parametrize("provider", ["groq", "gemini"])
@pytest.mark.parametrize("status", [429, 503])
def test_provider_errors(console, provider, status, caplog):
    client, spy = console
    spy.return_value = httpx.Response(status, text=KEY)
    result = run(client, provider)
    assert result.status_code == status and "detail" in result.json()
    assert KEY not in result.text + caplog.text


@pytest.mark.parametrize(
    "failure", ["detector", "partial", "state", "timeout", "bad_json"]
)
def test_blocked(console, failure):
    client, spy = console
    if failure == "detector":
        client.app.state.detector.detect = Mock(side_effect=ValueError())
    if failure == "partial":
        client.app.state.detector.detect = Mock(return_value=[])
    if failure == "state":
        client.app.state.vault.save = Mock(side_effect=RuntimeError())
    if failure == "timeout":
        spy.side_effect = httpx.ReadTimeout(KEY)
    if failure == "bad_json":
        spy.return_value = httpx.Response(200, text="invalid")
    response = run(client)
    assert response.status_code == 503 and KEY not in response.text
    if failure in {"detector", "partial", "state"}:
        spy.assert_not_awaited()


def test_missing_and_public_key(console, monkeypatch):
    client, spy = console
    assert run(client, secret="").status_code == 400
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("GEMINI_API_KEY", "environment-key")
    assert run(client, secret="", text="custom text").status_code == 400
    spy.assert_not_awaited()
    spy.return_value = gemini_response()
    assert run(client, secret="").status_code == 200
    assert not run(client, text="custom text").json()["shieldproxy"]["verified_sample"]


def test_tool_boundary_and_erasure(console):
    client, spy = console

    def seed():
        return run(client, "mock", secret="").json()["id"]

    def check(scope, user=SUBJECT):
        return client.post(
            TOOL,
            headers={"X-User-Id": user},
            json={"tool": "validate_pan", "completion_id": scope, "token": "<PAN_1>"},
        )

    scope = seed()
    result = check(scope)
    assert result.json() == {
        "receipt": {"tool": "validate_pan", "token": "<PAN_1>", "format_valid": True}
    }
    assert check(scope, "different").status_code == 404
    latest = seed()
    assert check(scope).status_code == 404
    assert client.delete("/v1/users/" + SUBJECT + "/data").status_code == 200
    assert check(latest).status_code == 404
    audit = client.get("/v1/audit/logs")
    events = audit.json()["events"]
    assert {"resolved", "erased"} <= {e["action"] for e in events}
    assert all(
        set(e) == {"action", "policy", "entity_type", "timestamp", "latency_ms"}
        for e in events
    )
    for value in ("ABCPD1234K", scope, SUBJECT):
        assert value not in result.text + audit.text
    spy.assert_not_called()


def test_docs_console(console):
    client, _ = console
    assert TITLE in client.get("/docs").text
    assert client.get("/openapi.json").json()["info"]["title"] == TITLE
    home = client.get("/")
    assert all(
        label in home.text
        for label in (
            "Proxy Playground",
            "Agent Tool Resolver",
            "Audit &amp; Erasure",
            "AbortController",
            "Gemini",
            "Groq",
        )
    )
    assert home.headers["Cache-Control"] == "no-store"
