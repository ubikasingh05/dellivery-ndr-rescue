import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.pii import mask
from app.tms import RateLimiter, TMSClient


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


def test_get_retries_after_500():
    replies = iter([httpx.Response(500), httpx.Response(200, json={"ok": 1})])
    client = TMSClient("https://tms.test", {}, sleep=lambda s: None,
                       transport=httpx.MockTransport(lambda request: next(replies)))
    assert client.get("/x") == {"ok": 1}


def test_rate_limiter_waits():
    now = [0.0]
    limiter = RateLimiter(limit=2, window=60, clock=lambda: now[0],
                          sleep=lambda s: now.__setitem__(0, now[0] + s))
    for _ in range(3):
        limiter.wait()
    assert now[0] == 60
