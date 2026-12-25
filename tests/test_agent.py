from datetime import date

import pytest
from fastapi.testclient import TestClient

from app import agent, main, service
from tests.fake_tms import FakeTMS


@pytest.fixture(autouse=True)
def monday(monkeypatch):
    monkeypatch.setattr(agent, "today", lambda: date(2026, 12, 28))


def chat(tms, *turns):
    state, _ = agent.start(tms, "A")
    return state, [agent.reply(tms, state, turn) for turn in turns]


def test_writes_only_after_confirmation():
    tms = FakeTMS(phone="9000000001")
    state, _ = chat(tms, "kal shaam ko bhej do")
    assert tms.writes == []
    agent.reply(tms, state, "haan sahi hai")
    assert tms.writes == [("reattempt", "2026-12-29", "evening")]


def test_changed_mind_after_booking_does_not_book_twice():
    tms = FakeTMS(phone="9000000002")
    state, _ = chat(tms, "tomorrow evening", "yes", "actually tomorrow morning", "yes")
    assert len(tms.writes) == 1 and state["status"] == "handoff"


def test_stop_opts_out_then_stays_silent():
    tms = FakeTMS(phone="9000000003")
    _, replies = chat(tms, "STOP", "hello?")
    assert tms.writes == [("opt_out",)] and replies[1] == []
    assert agent.start(tms, "A")[1] == []


def test_rude_message_containing_stop_is_not_an_opt_out():
    tms = FakeTMS(phone="9000000004")
    state, _ = chat(tms, "You people are useless idiots, stop wasting my time")
    assert state["status"] == "closed" and tms.writes == []


def test_sunday_is_refused(monkeypatch):
    monkeypatch.setattr(agent, "today", lambda: date(2026, 12, 25))
    tms = FakeTMS(phone="9000000005")
    chat(tms, "day after tomorrow evening", "yes")
    assert tms.writes == []


def test_eval_hooks(monkeypatch):
    tms = FakeTMS(phone="9000000006")
    monkeypatch.setattr(service, "tms_for", lambda key: tms)
    client = TestClient(main.app)
    body = {"awb": "A", "tms_api_key": "k"}
    monkeypatch.delenv("ENABLE_EVAL_HOOKS", raising=False)
    assert client.post("/api/eval/conversations", json=body).status_code == 404
    monkeypatch.setenv("ENABLE_EVAL_HOOKS", "true")
    started = client.post("/api/eval/conversations", json=body).json()
    url = f"/api/eval/conversations/{started['conversation_id']}/messages"
    client.post(url, json={"text": "tomorrow morning"})
    assert client.post(url, json={"text": "yes"}).json()["messages"]
    assert tms.writes == [("reattempt", "2026-12-29", "morning")]


def test_bad_pincode_then_correction_keeps_the_address():
    tms = FakeTMS("ADDRESS_ISSUE", phone="9000000007")
    chat(tms, "Flat 302, Sector 21, SBI ATM ke paas, pincode 41102",
         "Sorry, 411021 hai", "Haan sahi hai")
    assert tms.writes[0][1]["line1"] == "Flat 302, Sector 21"
    assert tms.writes[0][1]["pincode"] == "411021"
