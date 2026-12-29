import time
import json
import logging
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.engine.detector import load_packs
from app.engine.vault import tokenize, restore

IN, EU, US = "IN-DPDP", "EU-GDPR", "US-HIPAA"
URL = "/v1/chat/completions"
DELETE = "/v1/users/demo/data"
HEAD = {"X-Region-Policy": IN, "X-User-Id": "demo", "X-Consent-Purpose": "support"}


@pytest.fixture
def client():
    with TestClient(create_app()) as c:
        yield c


def post(c, *texts, policy=IN, **opts):
    return c.post(
        URL,
        headers={**HEAD, "X-Region-Policy": policy},
        json={"messages": [{"role": "user", "content": t} for t in texts], **opts},
    )


def content(response):
    assert response.status_code == 200
    return response.json()["choices"][0]["message"]["content"]


@pytest.mark.parametrize(
    "policy,kind,value",
    [
        (IN, "AADHAAR", "4567 8910-1234"),
        (IN, "PAN", "ABCPD-1234-K"),
        (IN, "UPI", "pay.me@okbank"),
        (IN, "PHONE", "+91 98765-43210"),
        (IN, "IFSC", "ABCD0123456"),
        (IN, "EMAIL", "aa@example.test"),
        (US, "SSN", "123-45-6789"),
        (US, "MRN", "MRN#A123456"),
        (US, "PHONE", "(202) 555-0100"),
        (US, "DOB", "01/20/1998"),
        (US, "EMAIL", "test@example.org"),
        (EU, "IP", "192.0.2.8"),
        (EU, "EMAIL", "abc+test@example.org"),
        (EU, "PHONE", "+33 6 12 34 56 78"),
        (EU, "IBAN", "DE89 3704 0044 0532 0130 00"),
        (EU, "VAT", "DE123456789"),
        (IN, "BANK", "12345678901234"),
    ],
)
def test_boundary(client, policy, kind, value, caplog):
    spy = AsyncMock(wraps=client.app.state.upstream)
    client.app.state.upstream = spy
    text = "acct " + value + " please"
    with caplog.at_level(logging.DEBUG):
        assert content(post(client, text, policy=policy)) == text
    args = spy.await_args.args
    assert args[0] == policy
    assert args[1]["messages"][0]["content"] == f"acct <{kind}_1> please"
    assert value not in caplog.text and text not in caplog.text
    events = [
        json.loads(r.message) for r in caplog.records if r.name == "privacy.audit"
    ]
    assert [e["action"] for e in events] == ["masked", "completed"]
    assert all(
        set(e) == {"policy", "entity_type", "action", "latency_ms", "timestamp"}
        for e in events
    )


@pytest.mark.parametrize("policy", [IN, EU, US])
@pytest.mark.parametrize("failure", ["timeout", "exception", "storage"])
def test_closed(client, policy, failure, caplog):
    s = client.app.state
    secret = "private@example.test"
    s.upstream = AsyncMock()
    if failure == "timeout":
        s.timeout = 0.005
        s.detector.detect = lambda *_: time.sleep(0.05) or []
    elif failure == "exception":
        s.detector.detect = Mock(side_effect=[[], RuntimeError(secret)])
    else:
        s.vault.save = Mock(side_effect=RuntimeError(secret))
    result = post(client, "ok", secret, policy=policy)
    assert result.status_code == 503
    assert secret not in result.text + caplog.text
    s.upstream.assert_not_awaited()
    assert s.audit.summary() == {"blocked": 1}


def test_consistent_tokens(client):
    s = client.app.state
    texts = ["a@example.test", "b@example.test a@example.test"]
    masked, values = tokenize(texts, [s.detector.detect(IN, t) for t in texts])
    assert masked == ["<EMAIL_1>", "<EMAIL_2> <EMAIL_1>"]
    assert [restore(t, values) for t in masked] == texts
    assert content(post(client, *texts)) == texts[-1]
    s.upstream = AsyncMock(return_value="<EMAIL_1>")
    assert content(post(client, "hello")) == "<EMAIL_1>"


def test_erase(client):
    s = client.app.state
    post(client, "a@example.test")
    s.vault.save("other", EU, "help", {}, s.vault.begin("other"))
    record = s.vault.read("demo")
    assert all(record[k] for k in ("history", "consent", "mappings"))
    assert "example" not in str(record["history"])
    for _ in range(2):
        assert client.delete(DELETE).json() == {"status": "erased"}
        assert s.vault.read("demo") == {}
        assert s.vault.read("other")
    assert client.get("/v1/audit/summary").json()["erased"] == 2


def test_failed_delete(client):
    client.app.state.vault.delete = Mock(side_effect=RuntimeError())
    assert client.delete(DELETE).status_code == 503


def test_invalid(client):
    s = client.app.state
    s.upstream = AsyncMock()
    assert post(client, "a", policy="oops").status_code == 400
    assert post(client, "<PAN_1>").status_code == 400
    assert post(client, "secret", model="secret").status_code == 400
    assert post(client, "a", stream=True).status_code == 422
    r = post(client, "a", tools=["secret"])
    assert r.status_code == 422 and "secret" not in r.text
    for missing in HEAD:
        assert (
            client.post(
                URL,
                headers={k: v for k, v in HEAD.items() if k != missing},
                json={"messages": [{"role": "user", "content": "a"}]},
            ).status_code
            == 400
        )
    s.upstream.assert_not_awaited()


def test_auth():
    with TestClient(create_app(key="demo")) as c:
        assert c.get("/health").status_code == 200
        assert c.delete(DELETE).status_code == 401
        assert (
            c.get(
                "/v1/audit/summary", headers={"Authorization": "Bearer demo"}
            ).status_code
            == 200
        )


def test_policy(client, tmp_path):
    assert set(load_packs()) == {IN, EU, US}
    assert not client.app.state.detector.detect(EU, "ABCPD1234K")
    with pytest.raises(ValueError):
        load_packs(tmp_path)
    with pytest.raises(RuntimeError):
        create_app(live=True)


def test_provider_failure(client, caplog):
    client.app.state.upstream = AsyncMock(side_effect=ValueError("secret"))
    r = post(client, "secret")
    assert r.status_code == 502 and "secret" not in caplog.text + r.text


def test_pending_write_cannot_undo_delete(client):
    store = client.app.state.vault
    old = store.begin("demo")
    client.delete(DELETE)
    current = store.begin("demo")
    assert current != old
    with pytest.raises(RuntimeError):
        store.save("demo", IN, "support", {"<EMAIL_1>": "private@example.test"}, old)
    assert store.read("demo") == {"generation": current}


def test_delete_during_inference(client):
    async def delayed(policy, payload):
        client.app.state.vault.delete("demo")
        return "<EMAIL_1>"

    client.app.state.upstream = delayed
    res = post(client, "secret@example.test")
    assert res.status_code == 503 and "secret" not in res.text
    assert client.app.state.vault.read("demo") == {}


@pytest.mark.parametrize(
    "policy,text,expected",
    [
        (IN, "अकाउंट 2420–71363–33775", "अकाउंट <BANK_1>"),
        (US, "dob 04.12.2008", "dob <DOB_1>"),
        (EU, "tél +32 471 22 33 44", "tél <PHONE_1>"),
    ],
)
def test_formats(client, policy, text, expected):
    spy = AsyncMock(wraps=client.app.state.upstream)
    client.app.state.upstream = spy
    assert content(post(client, text, policy=policy)) == text
    assert spy.await_args.args[1]["messages"][0]["content"] == expected


def test_region_provider(monkeypatch, client):
    from app.main import provider
    import httpx

    monkeypatch.setenv(
        "IN_DPDP_URL", "https://provider.example.test/v1/chat/completions"
    )
    monkeypatch.setenv("IN_DPDP_KEY", "dummy")
    captured = []

    async def receive(self, url, *, json, headers):
        captured.append((url, json, headers))
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={"choices": [{"message": {"content": "Answer <EMAIL_1>"}}]},
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", receive)
    client.app.state.upstream = provider
    assert content(post(client, "a@example.test")) == "Answer a@example.test"
    url, body, headers = captured[0]
    assert url == "https://provider.example.test/v1/chat/completions"
    assert body["messages"] == [{"role": "user", "content": "<EMAIL_1>"}]
    assert headers == {"Authorization": "Bearer dummy"}


def test_dataset():
    from eval.generate_dataset import generate
    from collections import Counter

    rows = generate()
    assert Counter(row["policy"] for row in rows) == {IN: 300, EU: 75, US: 75}
    assert sum(not row["labels"] for row in rows) == 90
    for row in rows:
        for start, end, kind in row["labels"]:
            assert 0 <= start < end <= len(row["text"])
