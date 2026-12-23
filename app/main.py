import os
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Dellivery NDR Rescue")

# In memory for now; replaced by a database on day 2.
conversations: dict[str, dict] = {}


class StartRequest(BaseModel):
    awb: str
    tms_api_key: str


class CustomerMessage(BaseModel):
    text: str


def require_eval_hooks() -> None:
    if os.getenv("ENABLE_EVAL_HOOKS", "").lower() != "true":
        raise HTTPException(status_code=404)


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/eval/conversations")
def start_conversation(body: StartRequest):
    require_eval_hooks()
    conversation_id = str(uuid.uuid4())
    # The API key is a secret: keep it out of logs and responses.
    conversations[conversation_id] = {"awb": body.awb, "tms_api_key": body.tms_api_key}
    # TODO day 2: read the NDR from the TMS and open according to the failure reason.
    text = f"Hi, we could not deliver your shipment {body.awb}. Can we help?"
    return {"conversation_id": conversation_id, "messages": [{"text": text}]}


@app.post("/api/eval/conversations/{conversation_id}/messages")
def customer_message(conversation_id: str, body: CustomerMessage):
    require_eval_hooks()
    if conversation_id not in conversations:
        raise HTTPException(status_code=404, detail="unknown conversation")
    # TODO day 2/3: understand the reply, write to the TMS, then answer.
    return {"messages": [{"text": "Thanks, we have received your message."}]}
