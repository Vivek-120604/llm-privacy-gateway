"""Explicit integration check against a local Redis test service and real Presidio."""

import uuid
from fastapi.testclient import TestClient
from app.main import create_app


def main():
    app = create_app(mode="hybrid", redis_url="redis://localhost:6379/15")
    user = uuid.uuid4().hex
    path = f"/v1/users/{user}/data"
    headers = {
        "X-User-Id": user,
        "X-Region-Policy": "IN-DPDP",
        "X-Consent-Purpose": "support",
    }
    value = "synthetic@example.test"
    assert app.state.detector.mode == "hybrid"
    with TestClient(app) as c:
        try:
            r = c.post(
                "/v1/chat/completions",
                headers=headers,
                json={"messages": [{"role": "user", "content": value}]},
            )
            assert r.json()["choices"][0]["message"]["content"] == value
            assert app.state.vault.read(user)["mappings"] == {"<EMAIL_1>": value}
            assert c.delete(path).status_code == 200
            assert not app.state.vault.read(user)
        finally:
            app.state.vault.delete(user)


if __name__ == "__main__":
    main()
