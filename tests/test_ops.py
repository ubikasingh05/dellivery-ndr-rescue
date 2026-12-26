from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import agent, main, service, store
from tests.fake_tms import FakeTMS


@pytest.fixture
def client(monkeypatch):
    store.db.execute("DELETE FROM conversations")
    store.db.execute("DELETE FROM optouts")
    monkeypatch.setenv("OPS_TOKEN", "secret")
    monkeypatch.setattr(agent, "today", lambda: date(2026, 12, 28))
    return TestClient(main.app)


def open_chat(monkeypatch, phone):
    tms = FakeTMS(phone=phone)
    monkeypatch.setattr(service, "tms_for", lambda key: tms)
    return tms, service.open_conversation("k", "A")[0]


H = {"X-Ops-Token": "secret"}


def test_console_needs_token(client):
    assert client.get("/api/ops/conversations").status_code == 401
    assert client.get("/api/ops/conversations", headers=H).status_code == 200


def test_takeover_silences_agent_but_stop_still_works(client, monkeypatch):
    tms, cid = open_chat(monkeypatch, "9100000001")
    client.post(f"/api/ops/conversations/{cid}/takeover", headers=H)
    assert service.customer_message(cid, "tomorrow evening") == []
    client.post(f"/api/ops/conversations/{cid}/send", headers=H, json={"text": "Desk here"})
    assert client.get(f"/api/chat/{cid}").json()["messages"][-1]["from"] == "operator"
    assert service.customer_message(cid, "STOP")
    refused = client.post(f"/api/ops/conversations/{cid}/send", headers=H, json={"text": "hi"})
    assert refused.status_code == 409 and tms.writes == [("opt_out",)]


def test_one_reminder_then_desk(client, monkeypatch):
    _, cid = open_chat(monkeypatch, "9100000002")
    later = datetime.now(timezone.utc) + timedelta(minutes=31)
    service.send_reminders(later)
    service.send_reminders(later)
    assert len(service.load(cid)["messages"]) == 2
    service.send_reminders(later + timedelta(minutes=31))
    assert service.load(cid)["status"] == "handoff"
    assert len(service.load(cid)["messages"]) == 2


def test_metrics_count_rescues(client, monkeypatch):
    _, cid = open_chat(monkeypatch, "9100000003")
    service.customer_message(cid, "tomorrow evening")
    service.customer_message(cid, "yes")
    result = client.get("/api/ops/metrics", headers=H).json()
    assert result["contacted"] == 1 and result["resolved"] == 1
