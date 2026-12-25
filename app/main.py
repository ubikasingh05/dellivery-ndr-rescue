import os
import threading
import uuid
from collections import defaultdict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app import agent, store
from app.tms import TMSError, TMSRejected, get_client

app = FastAPI(title="Dellivery NDR Rescue")

# API keys stay in memory only.
api_keys: dict[str, str] = {}
locks: dict[str, threading.Lock] = defaultdict(threading.Lock)


class StartRequest(BaseModel):
    awb: str
    tms_api_key: str


class CustomerMessage(BaseModel):
    text: str


def require_eval_hooks() -> None:
    if os.getenv("ENABLE_EVAL_HOOKS", "").lower() != "true":
        raise HTTPException(status_code=404)


def tms_for(api_key):
    return get_client(os.getenv("TMS_BASE_URL", "https://d2fx6o52qv8n2b.cloudfront.net"), api_key)


def as_messages(texts):
    return [{"text": t} for t in texts]


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/eval/conversations")
def start_conversation(body: StartRequest):
    require_eval_hooks()
    try:
        state, texts = agent.start(tms_for(body.tms_api_key), body.awb)
    except IndexError:
        raise HTTPException(status_code=404, detail="no NDR for this awb")
    except TMSRejected as exc:
        raise HTTPException(status_code=exc.status, detail="TMS rejected the request")
    except TMSError:
        raise HTTPException(status_code=503, detail="TMS unavailable")
    conversation_id = str(uuid.uuid4())
    api_keys[conversation_id] = body.tms_api_key
    store.save(conversation_id, state)
    return {"conversation_id": conversation_id, "messages": as_messages(texts)}


@app.post("/api/eval/conversations/{conversation_id}/messages")
def customer_message(conversation_id: str, body: CustomerMessage):
    require_eval_hooks()
    with locks[conversation_id]:
        state = store.load(conversation_id)
        api_key = api_keys.get(conversation_id) or os.getenv("TMS_API_KEY")
        if state is None or not api_key:
            raise HTTPException(status_code=404, detail="unknown conversation")
        texts = agent.reply(tms_for(api_key), state, body.text)
        store.save(conversation_id, state)
    return {"messages": as_messages(texts)}
