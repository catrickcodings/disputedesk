import pytest
from fastapi.testclient import TestClient

from app.main import app

COMPLAINT = {"customer_id": "C025", "text": "FitZone charged me £46.82 twice last month."}


@pytest.fixture
def client(temp_db, fake_agent):
    from app.main import limiter

    limiter.reset()  # each test starts with a fresh rate-limit budget
    with TestClient(app) as c:  # `with` runs the lifespan (creates tables)
        yield c


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_triage_creates_pending_case_with_audit(client):
    r = client.post("/triage", json=COMPLAINT)
    assert r.status_code == 201
    case = r.json()
    assert case["status"] == "pending_review"
    assert case["audit"][0]["action"] == "created"


def test_triage_validation_error(client):
    assert client.post("/triage", json={"customer_id": "25", "text": "hi"}).status_code == 422


def test_triage_unknown_customer_404(client):
    r = client.post("/triage", json={**COMPLAINT, "customer_id": "C999"})
    assert r.status_code == 404


def test_approve_then_cannot_approve_again(client):
    case_id = client.post("/triage", json=COMPLAINT).json()["id"]
    r = client.post(f"/cases/{case_id}/approve", json={"reviewer": "kartik"})
    assert r.status_code == 200 and r.json()["status"] == "approved"
    assert [a["action"] for a in r.json()["audit"]] == ["created", "approved"]
    again = client.post(f"/cases/{case_id}/approve", json={"reviewer": "kartik"})
    assert again.status_code == 409


def test_approve_with_edit_stores_final_reply(client):
    case_id = client.post("/triage", json=COMPLAINT).json()["id"]
    r = client.post(f"/cases/{case_id}/approve",
                    json={"reviewer": "kartik", "edited_reply": "Edited reply."})
    assert r.json()["final_reply"] == "Edited reply."


def test_reject(client):
    case_id = client.post("/triage", json=COMPLAINT).json()["id"]
    r = client.post(f"/cases/{case_id}/reject", json={"reviewer": "kartik", "reason": "Wrong tone"})
    assert r.json()["status"] == "rejected"


def test_list_and_filter_cases(client):
    client.post("/triage", json=COMPLAINT)
    assert len(client.get("/cases").json()) >= 1
    assert client.get("/cases", params={"status": "approved"}).json() == []


def test_case_404(client):
    assert client.get("/cases/99999").status_code == 404


def test_api_key_required_when_configured(client, monkeypatch):
    monkeypatch.setenv("APP_API_KEY", "secret-123")
    assert client.get("/cases").status_code == 401
    assert client.get("/cases", headers={"X-API-Key": "secret-123"}).status_code == 200
    assert client.get("/health").status_code == 200  # health stays public


def test_triage_is_rate_limited(client, monkeypatch):
    monkeypatch.setenv("TRIAGE_RATE_LIMIT", "2/minute")
    assert client.post("/triage", json=COMPLAINT).status_code == 201
    assert client.post("/triage", json=COMPLAINT).status_code == 201
    assert client.post("/triage", json=COMPLAINT).status_code == 429  # third call blocked
    assert client.get("/cases").status_code == 200  # reads are not limited
