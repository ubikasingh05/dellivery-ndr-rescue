"""Conversation logic. The message is parsed into data; this code decides what is written."""
from datetime import date, datetime, timedelta, timezone

from app import nlu, store
from app.pii import mask
from app.replies import SLOT_NAMES, say
from app.tms import TMSError, TMSRejected

IST = timezone(timedelta(hours=5, minutes=30))


def today() -> date:
    return datetime.now(IST).date()


def allowed_date(day: date) -> bool:
    return 0 <= (day - today()).days <= 3 and day.weekday() != 6


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def record(state, sender, text):
    """Add a message to the conversation and the shipment timeline, with PII masked."""
    state["messages"].append({"from": sender, "text": mask(text), "at": now()})
    store.event(state["awb"], f"{sender.upper()}_MESSAGE", mask(text))


def start(tms, awb, ndr=None):
    """Return (state, messages). No messages if the customer has opted out."""
    ndr = ndr or tms.ndr_for(awb)["data"][0]
    shipment = tms.shipment(awb)
    customer = ndr["customer"]
    lang = customer.get("preferred_language") or "en"
    lang = lang if lang in SLOT_NAMES else "en"
    state = {
        "awb": awb, "ndr_id": ndr["ndr_id"], "reason": ndr["reason_code"], "lang": lang,
        "city": ndr["address"]["city"], "phone_hash": store.phone_hash(customer["phone"]),
        "status": "active", "pending": None, "partial": {}, "misses": 0,
        "brand": ndr["brand"], "messages": [], "created_at": now(),
        "outcome": None, "resolved_at": None, "reminded_at": None,
    }
    if shipment.get("opted_out") or store.is_blocked(customer["phone"]):
        state["status"] = "opted_out"
        store.event(awb, "SKIPPED_OPTED_OUT")
        return state, []
    text = say(f"open_{state['reason']}", lang, name=customer["name"].split()[0],
               brand=ndr["brand"], amount=ndr["cod_amount"])
    record(state, "agent", text)
    return state, [text]


def reply(tms, state, text):
    """Handle one customer message. Changes `state` and returns the replies."""
    record(state, "customer", text)
    out = _decide(tms, state, text)
    for message in out:
        record(state, "agent", message)
    return out


def _handoff(state, why):
    state["status"] = "handoff"
    store.event(state["awb"], "HANDOFF", why)
    return [say("handoff", state["lang"])]


def _decide(tms, state, text):
    if state["status"] == "opted_out":
        return []
    found = nlu.parse(text)
    state["lang"] = lang = nlu.language(text, state["lang"])

    if found["opt_out"]:
        # Block locally first, so we stay silent even if the TMS call fails.
        store.block_phone(state["phone_hash"])
        state["status"] = "opted_out"
        store.event(state["awb"], "OPT_OUT")
        try:
            tms.opt_out(state["awb"])
        except (TMSError, TMSRejected) as exc:
            store.event(state["awb"], "WRITE_FAILED", f"opt-out: {exc}")
        return [say("opted_out", lang)]
    if state["status"] in ("closed", "human"):
        return []
    if found["abuse"]:
        state["status"] = "closed"
        store.event(state["awb"], "CLOSED_ABUSE")
        return [say("goodbye", lang)]
    if found["money"]:
        state["pending"] = None
        return [say("no_promise", lang)]
    if found["offtopic"]:
        return [say("redirect", lang)]
    if state["status"] == "handoff":
        return [say("handoff", lang)]
    if state["status"] == "done":
        return _handoff(state, "message after the outcome was saved")

    address = found["address"]
    if address and (state["reason"] == "ADDRESS_ISSUE" or "pincode" in address):
        return _address(tms, state, address)
    if found["rto"]:
        return _ask(state, {"action": "rto"}, "confirm_rto")
    if found["prepaid"]:
        return _ask(state, {"action": "prepaid"}, "confirm_prepaid")
    if found["day"] is not None or found["slot"]:
        return _slot(state, found)
    if state["pending"] and found["yes"] and not found["no"]:
        return _write(tms, state)
    if state["pending"] and found["no"]:
        state["pending"], state["partial"] = None, {}
        return [say(f"open_{state['reason']}", lang, name="", brand="", amount="")
                if state["reason"] == "ADDRESS_ISSUE" else say("ask_day_slot", lang)]

    state["misses"] += 1
    if state["misses"] >= 2:
        return _handoff(state, "could not understand the customer")
    return [say("need_address" if state["reason"] == "ADDRESS_ISSUE" else "ask_day_slot", lang)]


def _ask(state, pending, key, **values):
    state["pending"], state["misses"] = pending, 0
    return [say(key, state["lang"], **values)]


def _slot(state, found):
    partial = state["partial"]
    if found["day"] is not None:
        partial["date"] = (today() + timedelta(days=found["day"])).isoformat()
    if found["slot"]:
        partial["slot"] = found["slot"]
    if "date" in partial and not allowed_date(date.fromisoformat(partial["date"])):
        del partial["date"]
        state["pending"] = None
        return [say("bad_date", state["lang"])]
    if "date" not in partial or "slot" not in partial:
        state["pending"] = None
        return [say("ask_day_slot", state["lang"])]
    shown = date.fromisoformat(partial["date"]).strftime("%d/%m")
    return _ask(state, {"action": "reattempt", **partial}, "confirm_reattempt",
                date=shown, slot=SLOT_NAMES[state["lang"]][partial["slot"]])


def _address(tms, state, new):
    partial = state["partial"]
    partial.update(new)
    state["pending"] = None
    pin = partial.get("pincode")
    if pin:
        try:
            check = tms.pincode(pin) if len(pin) == 6 else {}
        except TMSRejected:
            check = {}
        except TMSError:
            return _handoff(state, "pincode check unavailable")
        if not (check.get("valid") and check.get("serviceable")):
            del partial["pincode"]
            return [say("bad_pincode", state["lang"])]
    if "line1" not in partial or "pincode" not in partial:
        return [say("need_address", state["lang"])]
    body = {"line1": partial["line1"], "landmark": partial.get("landmark", ""),
            "city": state["city"], "pincode": partial["pincode"]}
    shown = ", ".join(v for v in body.values() if v)
    return _ask(state, {"action": "address_update", "address": body}, "confirm_address",
                address=shown)


def _write(tms, state):
    pending, awb, ndr_id = state["pending"], state["awb"], state["ndr_id"]
    action = pending["action"]
    if action == "reattempt" and not allowed_date(date.fromisoformat(pending["date"])):
        state["pending"], state["partial"] = None, {}
        return [say("bad_date", state["lang"])]
    if action == "reattempt" and not store.claim(ndr_id):
        return _handoff(state, "a re-attempt is already booked for this NDR")
    try:
        if action == "reattempt":
            tms.reattempt(awb, ndr_id, pending["date"], pending["slot"], "confirmed on chat")
        elif action == "address_update":
            tms.update_address(awb, ndr_id, pending["address"])
        elif action == "prepaid":
            tms.prepaid(awb, ndr_id)
        else:
            tms.rto(awb, ndr_id, "customer confirmed on chat")
    except TMSRejected as exc:
        store.release(ndr_id)
        return _handoff(state, f"TMS rejected {action}: {exc.status}")
    except TMSError:
        # Outcome unknown, so keep the claim and never tell the customer it worked.
        return _handoff(state, f"TMS unreachable during {action}; check the shipment")
    state["status"], state["pending"] = "done", None
    state["outcome"], state["resolved_at"] = action, now()
    store.event(awb, "OUTCOME_SAVED", action)
    return [say(f"done_{action.split('_')[0]}", state["lang"])]
