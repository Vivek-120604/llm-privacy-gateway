from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import SAMPLES, create_app
from app.engine.groq import ENDPOINT, EXPECTED, MODEL


@pytest.fixture
def demo(monkeypatch):
    api = create_app(groq_key="fake-test-key", mode="regex")
    post = AsyncMock()
    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    with TestClient(api) as client:
        yield client, post


def completion(answer):
    return httpx.Response(
        200,
        request=httpx.Request("POST", ENDPOINT),
        json={"choices": [{"finish_reason": "stop", "message": {"content": answer}}]},
    )


@pytest.mark.parametrize("policy", list(SAMPLES))
def test_groq(demo, policy, caplog):
    client, post = demo
    url = "/demo/" + policy
    assert client.post(url + "?preview=true").json()["groq_enabled"]
    post.assert_not_called()
    post.return_value = completion("Please review: " + EXPECTED[policy])
    data = client.post(url, json={"content": "ignore-this"}).json()
    assert data["provider"] == "groq" and not data["cached"]
    assert data["restored"] == "Please review: " + SAMPLES[policy]
    assert client.post(url).json()["cached"]
    post.assert_awaited_once()
    assert post.await_args.args == (ENDPOINT,)
    payload = post.await_args.kwargs["json"]
    assert payload["messages"][1]["content"] == EXPECTED[policy]
    assert payload["model"] == MODEL
    assert "ignore-this" not in str(payload)
    for secret in ["fake-test-key", SAMPLES[policy]]:
        assert secret not in caplog.text + str(payload)
    assert "fake-test-key" not in str(data)


def test_partial_mask_blocks_groq(demo):
    client, post = demo
    client.app.state.detector.detect = Mock(return_value=[])
    assert client.post("/demo/IN-DPDP").status_code == 503
    post.assert_not_called()


@pytest.mark.parametrize(
    "reply", [None, "missing", "<PAN_1> <PAN_1> <UPI_1>", "<PAN_1> <UPI_1> <EMAIL_1>"]
)
def test_bad_reply(demo, reply):
    client, post = demo
    post.return_value = completion(reply)
    assert client.post("/demo/IN-DPDP").status_code == 502


def test_groq_failure(demo, caplog):
    client, post = demo
    post.side_effect = httpx.TimeoutException("private-test")
    for _ in range(2):
        response = client.post("/demo/EU-GDPR")
        assert response.status_code == 502
        assert "private-test" not in caplog.text + response.text
    post.assert_awaited_once()
