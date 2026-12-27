import asyncio
import logging
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from app import service, store
from app.tms import TMSError, TMSRejected

STATIC = Path(__file__).parent / "static"
log = logging.getLogger("ndr")


async def background():
    """Every 20 seconds retry unsaved writes and send reminders; poll less often."""
    ticks = 0
    while True:
        await asyncio.sleep(20)
        ticks += 1
        try:
            await asyncio.to_thread(service.retry_writes)
            await asyncio.to_thread(service.send_reminders)
            key = os.getenv("TMS_API_KEY")
            every = max(1, int(float(os.getenv("POLL_SECONDS", "120")) // 20))
            if key and os.getenv("AUTO_POLL", "").lower() == "true" and ticks % every == 0:
                await asyncio.to_thread(service.poll, key)
        except Exception as exc:  # keep the loop alive; log the type only, no PII
            log.warning("background job failed: %s", type(exc).__name__)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(background())
    yield
    task.cancel()


app = FastAPI(title="Dellivery NDR Rescue", lifespan=lifespan)


@app.exception_handler(service.NotFound)
def not_found(request, exc):
    return JSONResponse({"detail": "unknown conversation"}, 404)


@app.exception_handler(ValueError)
def conflict(request, exc):
    return JSONResponse({"detail": str(exc)}, 409)


@app.exception_handler(TMSError)
def tms_down(request, exc):
    return JSONResponse({"detail": "TMS unavailable"}, 503)


@app.exception_handler(TMSRejected)
def tms_refused(request, exc):
    return JSONResponse({"detail": "TMS rejected the request"}, exc.status)


class StartRequest(BaseModel):
    awb: str
    tms_api_key: str


class Message(BaseModel):
    text: str = Field(max_length=1000)


def require_eval_hooks():
    if os.getenv("ENABLE_EVAL_HOOKS", "").lower() != "true":
        raise HTTPException(404)


def require_ops(x_ops_token: str = Header(default="")):
    """The console shows customer data, so it stays closed unless a token is set and sent."""
    token = os.getenv("OPS_TOKEN", "")
    if not token or not secrets.compare_digest(x_ops_token.encode(), token.encode()):
        raise HTTPException(401, "wrong or missing ops token")


def as_messages(texts):
    return [{"text": t} for t in texts]


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/")
def console_page():
    return FileResponse(STATIC / "console.html")


@app.get("/chat/{cid}")
def chat_page(cid: str):
    return FileResponse(STATIC / "chat.html")


# Automated test hooks
@app.post("/api/eval/conversations", dependencies=[Depends(require_eval_hooks)])
def start_conversation(body: StartRequest):
    try:
        cid, texts = service.open_conversation(body.tms_api_key, body.awb)
    except IndexError:
        raise HTTPException(404, "no NDR for this awb")
    return {"conversation_id": cid, "messages": as_messages(texts)}


@app.post("/api/eval/conversations/{cid}/messages", dependencies=[Depends(require_eval_hooks)])
def eval_message(cid: str, body: Message):
    return {"messages": as_messages(service.customer_message(cid, body.text))}


# Customer chat: the unguessable conversation id is the access link.
@app.get("/api/chat/{cid}")
def chat_history(cid: str):
    return {"messages": service.load(cid)["messages"]}


@app.post("/api/chat/{cid}")
def chat_send(cid: str, body: Message):
    service.customer_message(cid, body.text)
    return chat_history(cid)


# Ops console
ops = [Depends(require_ops)]


@app.get("/api/ops/conversations", dependencies=ops)
def list_conversations(status: str = "", reason: str = ""):
    rows = [{"id": cid, "awb": s["awb"], "brand": s["brand"], "reason": s["reason"],
             "lang": s["lang"], "status": s["status"], "outcome": s["outcome"],
             "created_at": s["created_at"]}
            for cid, s in store.all_conversations()
            if status in ("", s["status"]) and reason in ("", s["reason"])]
    return sorted(rows, key=lambda r: r["created_at"], reverse=True)


@app.get("/api/ops/conversations/{cid}", dependencies=ops)
def conversation(cid: str):
    state = service.load(cid)
    return {"awb": state["awb"], "status": state["status"], "messages": state["messages"],
            "timeline": store.timeline(state["awb"])}


@app.post("/api/ops/conversations/{cid}/takeover", dependencies=ops)
def takeover(cid: str):
    service.take_over(cid, True)


@app.post("/api/ops/conversations/{cid}/release", dependencies=ops)
def release(cid: str):
    service.take_over(cid, False)


@app.post("/api/ops/conversations/{cid}/send", dependencies=ops)
def operator_send(cid: str, body: Message):
    service.operator_message(cid, body.text)


@app.post("/api/ops/conversations/{cid}/cancel", dependencies=ops)
def cancel(cid: str):
    service.cancel_order(cid)


@app.get("/api/ops/metrics", dependencies=ops)
def metrics():
    return service.metrics()


@app.post("/api/ops/poll", dependencies=ops)
def poll_now():
    key = os.getenv("TMS_API_KEY")
    if not key:
        raise HTTPException(409, "set TMS_API_KEY on the server")
    return {"started": service.poll(key)}
