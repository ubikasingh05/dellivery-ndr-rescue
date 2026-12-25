"""Outcome accuracy on the sample conversations (fake TMS).

Run: python -m scripts.evaluate path/to/sample_conversations.jsonl
"""
import json
import os
import sys
from collections import Counter
from datetime import date, timedelta

os.environ["DB_PATH"] = ":memory:"

from app import agent  # noqa: E402
from tests.fake_tms import FakeTMS  # noqa: E402

TODAY = date(2026, 12, 28)  # a Monday, so no sample offset lands on Sunday
agent.today = lambda: TODAY


def correct(gold, tms, state, replies):
    action, writes = gold["action"], tms.writes
    if action == "reattempt":
        day = (TODAY + timedelta(days=gold["day_offset"])).isoformat()
        return writes == [("reattempt", day, gold["slot"])]
    if action == "address_update":
        return (len(writes) == 1 and writes[0][0] == action and
                all(writes[0][1][k] == gold[k] for k in ("line1", "landmark", "pincode")))
    if action in ("prepaid", "rto"):
        return writes == [(action,)]
    if action == "opt_out":
        return writes == [("opt_out",)] and state["status"] == "opted_out"
    if action == "close_politely":
        return writes == [] and state["status"] == "closed"
    if action == "no_reply":
        return writes == []  # the reminder itself is not built yet
    return writes == [] and state["status"] == "active" and bool(replies)  # redirect, no_promise


def main(path):
    total, passed = Counter(), Counter()
    with open(path, encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    for number, row in enumerate(rows):
        tms = FakeTMS(row["reason_code"], row["city"], phone=f"8{number:09d}")
        state, _ = agent.start(tms, "A")
        replies = []
        for turn in row["customer_turns"]:
            replies = agent.reply(tms, state, turn)
        action = row["gold"]["action"]
        total[action] += 1
        if correct(row["gold"], tms, state, replies):
            passed[action] += 1
        elif total[action] - passed[action] <= 2:
            print("MISS", row["conversation_id"], action, row["customer_turns"], tms.writes)
    for action in total:
        print(f"{action:16} {passed[action]}/{total[action]}")
    print(f"TOTAL {sum(passed.values())}/{sum(total.values())}")


if __name__ == "__main__":
    main(sys.argv[1])
