import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as c:
        r = c.post("/reset")
        assert r.json()["ok"] is True
        yield c


@pytest.fixture()
def call(client):
    def _call(tool, caller_id, role, args=None):
        resp = client.post(
            f"/tools/{tool}",
            json={"caller_id": caller_id, "role": role, "args": args or {}},
        )
        assert resp.status_code == 200, resp.text
        return resp.json()

    return _call