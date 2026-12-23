import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.pii import mask
from app.tms import RateLimiter, TMSClient, TMSRejected


def client_for(handler):
    return TMSClient("https://tms.test", "k", sleep=lambda s: None,
                     transport=httpx.MockTransport(handler))


def test_eval_hooks(monkeypatch):
    client = TestClient(app)
    body = {"awb": "A1", "tms_api_key": "k"}
    monkeypatch.delenv("ENABLE_EVAL_HOOKS", raising=False)
    assert client.post("/api/eval/conversations", json=body).status_code == 404
    monkeypatch.setenv("ENABLE_EVAL_HOOKS", "true")
    started = client.post("/api/eval/conversations", json=body).json()
    url = f"/api/eval/conversations/{started['conversation_id']}/messages"
    assert client.post(url, json={"text": "hello"}).json()["messages"]


def test_mask_keeps_pincode():
    assert mask("call +91 98765 43210, pin 700001") == "call [PHONE], pin 700001"


def test_lost_write_is_resent_with_same_key():
    keys = []

    def handler(request):
        keys.append(request.headers["Idempotency-Key"])
        if len(keys) == 1:
            raise httpx.ReadTimeout("response lost", request=request)
        return httpx.Response(200, json={"ok": True})

    assert client_for(handler).reattempt("A1", "N1", "2026-12-24", "morning") == {"ok": True}
    assert len(keys) == 2 and keys[0] == keys[1]


def test_rejected_write_is_not_retried():
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(422, text="pincode not served")

    with pytest.raises(TMSRejected):
        client_for(handler).update_address("A1", "N1", {"pincode": "000000"})
    assert len(calls) == 1


def test_pagination():
    def handler(request):
        page = int(request.url.params["page"])
        return httpx.Response(200, json={"items": [page], "next_page": 2 if page == 1 else None})

    assert list(client_for(handler).iter_ndr()) == [1, 2]


def test_rate_limiter_waits():
    now = [0.0]
    limiter = RateLimiter(limit=2, window=60, clock=lambda: now[0],
                          sleep=lambda s: now.__setitem__(0, now[0] + s))
    for _ in range(3):
        limiter.wait()
    assert now[0] == 60
