"""Chats that went wrong on the live site on Saturday 26 December."""
import threading
from datetime import date

import pytest

from app import agent, service, store
from tests.fake_tms import FakeTMS


@pytest.fixture(autouse=True)
def saturday(monkeypatch):
    monkeypatch.setattr(agent, "today", lambda: date(2026, 12, 26))


def chat(tms, *turns):
    state, _ = agent.start(tms, "A")
    return state, [agent.reply(tms, state, turn)[0] for turn in turns]


@pytest.mark.parametrize("turns", [
    ("no i dont want it", "yes"),
    ("no", "yes"),
    ("nhi chahiye", "haan"),
    ("cancel my order", "cancel it"),
    ("no", "nhi chahiye", "ok"),
])
def test_cancel_is_completed(turns):
    tms = FakeTMS("CUSTOMER_REFUSED", phone="93" + str(abs(hash(turns)))[:8])
    state, _ = chat(tms, *turns)
    assert tms.writes == [("rto",)] and state["status"] == "done"


def test_dont_cancel_is_not_a_cancel():
    tms = FakeTMS(phone="9400000001")
    chat(tms, "cancel", "no, dont cancel it", "yes")
    assert tms.writes == []


def test_sunday_lists_the_open_days_and_weekdays_work():
    tms = FakeTMS("COD_NOT_READY", phone="9400000002")
    state, replies = chat(tms, "kal subah", "monday subah", "haan")
    assert "28/12, 29/12" in replies[0] and "28/12" in replies[1]
    assert tms.writes == [("reattempt", "2026-12-28", "morning")]


def test_typed_date_then_time():
    tms = FakeTMS(phone="9400000003")
    chat(tms, "29/12", "evening", "yes")
    assert tms.writes == [("reattempt", "2026-12-29", "evening")]


def test_clear_message_after_confusion_resumes():
    tms = FakeTMS(phone="9400000004")
    state, _ = chat(tms, "hmm", "what", "??", "cancel", "yes")
    assert tms.writes == [("rto",)] and state["status"] == "done"


def test_double_fetch_does_not_duplicate(monkeypatch):
    store.db.execute("DELETE FROM conversations")
    tms = FakeTMS(phone="9400000005")
    tms.iter_ndr = lambda: iter([tms.ndr])
    monkeypatch.setattr(service, "tms_for", lambda key: tms)
    threads = [threading.Thread(target=service.poll, args=("k",)) for _ in range(5)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(store.all_conversations()) == 1


def test_desk_can_cancel(monkeypatch):
    tms = FakeTMS(phone="9400000006")
    monkeypatch.setattr(service, "tms_for", lambda key: tms)
    cid, _ = service.open_conversation("k", "A")
    service.take_over(cid, True)
    service.cancel_order(cid)
    assert tms.writes == [("rto",)] and service.load(cid)["status"] == "done"
