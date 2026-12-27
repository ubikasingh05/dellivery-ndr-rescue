"""Shared by the eval hooks, customer chat, ops console and background job."""
import os
import threading
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from statistics import median

from app import agent, store
from app.replies import say
from app.tms import get_client

RESCUES = {"reattempt", "address_update", "prepaid"}
api_keys: dict[str, str] = {}  # memory only, never stored
locks: dict[str, threading.Lock] = defaultdict(threading.Lock)


poll_lock = threading.Lock()


class NotFound(Exception):
    pass


def tms_for(api_key):
    return get_client(os.getenv("TMS_BASE_URL", "https://d2fx6o52qv8n2b.cloudfront.net"), api_key)


def open_conversation(api_key, awb, ndr=None):
    state, texts = agent.start(tms_for(api_key), awb, ndr)
    cid = str(uuid.uuid4())
    api_keys[cid] = api_key
    store.save(cid, state)
    return cid, texts


def load(cid):
    state = store.load(cid)
    if state is None:
        raise NotFound(cid)
    return state


def customer_message(cid, text):
    with locks[cid]:
        state = load(cid)
        api_key = api_keys.get(cid) or os.getenv("TMS_API_KEY")
        if not api_key:
            raise NotFound(cid)
        replies = agent.reply(tms_for(api_key), state, text)
        store.save(cid, state)
    return replies


def take_over(cid, human: bool):
    with locks[cid]:
        state = load(cid)
        if state["status"] == "opted_out":
            raise ValueError("customer has opted out")
        if human:
            state["status"], state["pending"] = "human", None
        elif state["status"] == "human":
            state["status"] = "done" if state["outcome"] else "active"
        store.event(state["awb"], "TAKEOVER" if human else "RELEASED")
        store.save(cid, state)


def operator_message(cid, text):
    with locks[cid]:
        state = load(cid)
        if state["status"] != "human":
            raise ValueError("take over the conversation first")
        agent.record(state, "operator", text)
        store.save(cid, state)


def poll(api_key, limit=5):
    """Start conversations for open NDRs not yet seen. Small batches respect the rate limit."""
    with poll_lock:  # two clicks at once must not contact the same customer twice
        seen = {state["awb"] for _, state in store.all_conversations()}
        started = 0
        for ndr in tms_for(api_key).iter_ndr():
            if started >= limit:
                break
            if ndr["awb"] not in seen:
                open_conversation(api_key, ndr["awb"], ndr)
                seen.add(ndr["awb"])
                started += 1
        return started


def retry_writes():
    """Finish confirmed outcomes that the TMS did not acknowledge."""
    for cid, saved in store.all_conversations():
        if saved["status"] != "saving":
            continue
        with locks[cid]:
            state = load(cid)
            api_key = api_keys.get(cid) or os.getenv("TMS_API_KEY")
            if state["status"] != "saving" or not api_key:
                continue
            texts = agent.save_outcome(tms_for(api_key), state)
            if state["status"] != "saving":
                for text in texts:
                    agent.record(state, "agent", text)
            store.save(cid, state)


def cancel_order(cid):
    """The desk cancels for the customer: write RTO to the TMS and complete the conversation."""
    with locks[cid]:
        state = load(cid)
        if state["status"] not in ("human", "handoff", "saving"):
            raise ValueError("take over the conversation first")
        api_key = api_keys.get(cid) or os.getenv("TMS_API_KEY")
        if not api_key:
            raise NotFound(cid)
        state["pending"] = {"action": "rto"}
        for text in agent._write(tms_for(api_key), state):
            agent.record(state, "agent", text)
        store.save(cid, state)
        if state["status"] == "saving":
            raise ValueError("TMS is not answering. The cancellation is queued and will retry by itself.")
        if state["status"] != "done":
            raise ValueError("the TMS refused the cancellation; see the timeline")


def send_reminders(now=None):
    """One reminder to a silent customer; if still silent, hand to the desk."""
    now = now or datetime.now(timezone.utc)
    wait = timedelta(minutes=float(os.getenv("REMIND_AFTER_MINUTES", "30")))
    for cid, _ in store.all_conversations():
        with locks[cid]:
            state = load(cid)
            if state["status"] != "active" or any(m["from"] == "customer" for m in state["messages"]):
                continue
            since = datetime.fromisoformat(state["reminded_at"] or state["created_at"])
            if now - since < wait or store.is_blocked_hash(state["phone_hash"]):
                continue
            if state["reminded_at"]:
                state["status"] = "handoff"
                state["handoff_reason"] = "no reply"
                store.event(state["awb"], "HANDOFF", "no reply after reminder")
            else:
                agent.record(state, "agent", say("reminder", state["lang"]))
                state["reminded_at"] = now.isoformat()
            store.save(cid, state)


def metrics():
    states = [s for _, s in store.all_conversations()]
    contacted = [s for s in states if s["messages"]]
    resolved = [s for s in contacted if s["outcome"]]
    rescued = [s for s in resolved if s["outcome"] in RESCUES]
    minutes = [(datetime.fromisoformat(s["resolved_at"]) - datetime.fromisoformat(s["created_at"])).total_seconds() / 60
               for s in resolved]
    return {"contacted": len(contacted), "resolved": len(resolved),
            "rescued_pct": round(100 * len(rescued) / len(contacted), 1) if contacted else 0,
            "median_minutes_to_resolve": round(median(minutes), 1) if minutes else None,
            "waiting_for_desk": sum(s["status"] in ("handoff", "human") for s in states)}
