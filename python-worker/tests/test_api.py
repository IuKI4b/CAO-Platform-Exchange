from fastapi.testclient import TestClient

from app import main
from app.config import settings


def test_health():
    assert TestClient(main.app).get("/health").json() == {"ok": True}


def test_formats_requires_token(monkeypatch):
    monkeypatch.setattr(settings, "internal_api_token", "secret")
    c = TestClient(main.app)
    assert c.get("/formats").status_code == 401
    r = c.get("/formats", headers={"Authorization": "Bearer secret"})
    assert r.status_code == 200 and {"input": "dxf", "output": "json"} in r.json()


def test_create_job_enqueues(monkeypatch):
    monkeypatch.setattr(settings, "internal_api_token", "secret")
    sent = {}

    class FakeTask:
        id = "t1"

    monkeypatch.setattr(
        main.convert_job, "delay", lambda *a: sent.setdefault("args", a) and FakeTask()
    )
    r = TestClient(main.app).post(
        "/jobs",
        headers={"Authorization": "Bearer secret"},
        json={"job_id": "j1", "input_key": "in/a.dxf", "input_format": "dxf", "output_format": "svg"},
    )
    assert r.status_code == 202 and r.json() == {"task_id": "t1"}
    assert sent["args"] == ("j1", "in/a.dxf", "dxf", "svg")
