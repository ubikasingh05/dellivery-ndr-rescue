"""Conversation logic. The message is parsed into data; this code decides what is written."""
from datetime import date, datetime, timedelta, timezone

from app import nlu, store
from app.pii import mask
from app.replies import SLOT_NAMES, say
from app.tms import TMSError, TMSRejected

IST = timezone(timedelta(hours=5, minutes=30))


MAX_TRIES = 10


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


def open_dates() -> list[date]:
    days = (today() + timedelta(days=n) for n in range(4))
    return [d for d in days if allowed_date(d)]


def show(day: date) -> str:
    return day.strftime("%d/%m")


def bad_date(state):
    return [say("bad_date", state["lang"], dates=", ".join(show(d) for d in open_dates()))]


def requested_date(found):
    """The day the customer named, or None."""
    if found["date"]:
        day, month = found["date"]
        try:
            wanted = date(today().year, month, day)
            return wanted if wanted >= today() else wanted.replace(year=wanted.year + 1)
        except ValueError:
            return None
    if found["day"] is not None:
        return today() + timedelta(days=found["day"])
    if found["weekday"] is not None:
        return today() + timedelta(days=(found["weekday"] - today().weekday()) % 7)
    return None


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
    state["status"], state["handoff_reason"] = "handoff", why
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
    address = found["address"]
    wanted = None if address else requested_date(found)
    clear = bool(address or wanted or found["slot"] or found["rto"] or found["prepaid"])
    if state["status"] == "handoff":
        # If we only failed to understand, or the customer was silent, carry on once it is clear.
        if not (clear and state.get("handoff_reason") in ("unclear", "no reply")):
            return [say("handoff", lang)]
        state["status"], state["misses"] = "active", 0
    if state["status"] == "saving":
        return [say("saving", lang)]
    if state["status"] == "done":
        return _handoff(state, "message after the outcome was saved")

    pending = state["pending"]
    # "yes", or repeating the same request ("cancel it"), confirms what we just asked.
    if pending and not found["no"] and not found["keep"] and not (address or wanted or found["slot"]):
        other = (found["rto"] and pending["action"] != "rto") or (found["prepaid"] and pending["action"] != "prepaid")
        repeated = found[pending["action"]] if pending["action"] in ("rto", "prepaid") else False
        if not other and (found["yes"] or repeated):
            return _write(tms, state)

    if address and (state["reason"] == "ADDRESS_ISSUE" or "pincode" in address):
        return _address(tms, state, address)
    if found["rto"]:
        return _ask(state, {"action": "rto"}, "confirm_rto")
    if found["prepaid"]:
        return _ask(state, {"action": "prepaid"}, "confirm_prepaid")
    if wanted or found["slot"]:
        return _slot(state, wanted, found["slot"])
    if found["no"] or found["keep"]:
        if pending or found["keep"]:
            state["pending"], state["partial"], state["misses"] = None, {}, 0
            return [say("need_address" if state["reason"] == "ADDRESS_ISSUE" else "ask_day_slot", lang)]
        # A bare "no" to our first question: ask directly whether to cancel.
        return _ask(state, {"action": "rto"}, "confirm_rto")

    state["misses"] += 1
    if state["misses"] >= 3:
        return _handoff(state, "unclear")
    if state["reason"] == "ADDRESS_ISSUE":
        return [say("need_address", lang)]
    return [say("help", lang, date=show(open_dates()[0]))]


def _ask(state, pending, key, **values):
    state["pending"], state["misses"] = pending, 0
    return [say(key, state["lang"], **values)]


def _slot(state, wanted, slot):
    partial = state["partial"]
    state["misses"], state["pending"] = 0, None
    if slot:
        partial["slot"] = slot
    if wanted:
        partial["date"] = wanted.isoformat()
    if "date" in partial and not allowed_date(date.fromisoformat(partial["date"])):
        del partial["date"]
        return bad_date(state)
    if "date" not in partial:
        return [say("ask_day", state["lang"], slot=SLOT_NAMES[state["lang"]][partial["slot"]],
                    dates=", ".join(show(d) for d in open_dates()))]
    shown = show(date.fromisoformat(partial["date"]))
    if "slot" not in partial:
        return [say("ask_slot", state["lang"], date=shown)]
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
    pending = state["pending"]
    if pending["action"] == "reattempt":
        if not allowed_date(date.fromisoformat(pending["date"])):
            state["pending"], state["partial"] = None, {}
            return bad_date(state)
        if not store.claim(state["ndr_id"]):
            return _handoff(state, "a re-attempt is already booked for this NDR")
    state["tries"] = 0
    return save_outcome(tms, state)


def _applied(tms, state) -> bool:
    """Did the write happen even though we got no answer? Ask the shipment."""
    pending = state["pending"]
    try:
        shipment = tms.shipment(state["awb"])
    except (TMSError, TMSRejected):
        return False
    action = pending["action"]
    if action == "reattempt":
        return pending["date"] in str(shipment.get("next_attempt"))
    if action == "address_update":
        current = shipment.get("address") or {}
        return all(current.get(k) == pending["address"][k] for k in ("line1", "pincode"))
    if action == "prepaid":
        return str(shipment.get("payment_mode")).lower() == "prepaid"
    return "RTO" in str(shipment.get("status")).upper()


def save_outcome(tms, state):
    """Send the confirmed outcome. Safe to repeat: the Idempotency-Key stays the same."""
    pending, awb, ndr_id = state["pending"], state["awb"], state["ndr_id"]
    action = pending["action"]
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
        return _handoff(state, f"TMS rejected {action}: {exc.status} {mask(str(exc.detail))}")
    except TMSError as exc:
        if not _applied(tms, state):
            # Never say "done" without proof. Keep the request and try again later.
            state["tries"] += 1
            store.event(awb, "WRITE_FAILED", mask(str(exc)))
            if state["tries"] >= MAX_TRIES:
                return _handoff(state, f"TMS unreachable during {action}; check the shipment")
            state["status"] = "saving"
            return [say("saving", state["lang"])]
    state["status"], state["pending"] = "done", None
    state["outcome"], state["resolved_at"] = action, now()
    store.event(awb, "OUTCOME_SAVED", action)
    return [say(f"done_{action.split('_')[0]}", state["lang"])]
