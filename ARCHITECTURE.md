# Architecture

TMS -> orchestrator -> customer chat -> TMS write-back -> ops console

| File | Role |
|---|---|
| app/tms.py | Rate limit, retries, pagination, idempotent writes |
| app/nlu.py | Message to structured data |
| app/agent.py | Conversation state and write decisions |
| app/replies.py | All customer-facing text |
| app/store.py | SQLite: conversations, timeline, bookings, opt-outs |
| app/service.py | Conversations, takeover, polling, reminders, metrics |
| app/main.py | HTTP API, eval hooks, ops authentication |
| app/static/ | Customer chat and ops console |

## Decisions
- Messages are parsed by rules, not an LLM: no personal data leaves the server and there is no
  per-message cost. The limit is unfamiliar wording; unclear messages go to the desk.
- Replies are fixed templates, so the agent cannot promise a discount or refund.
- Nothing is written before the customer confirms.
- Every write carries an Idempotency-Key; the database allows one re-attempt per NDR.
- If a write gets no answer, the shipment is read to see whether it happened. If not, the
  conversation shows "saving" and is retried every 20 seconds, then handed to the desk.
  The customer is never told it worked without confirmation.
- TMS API keys are kept in memory only.

## Not built / next
- Per-brand configuration, voice calls, real WhatsApp, webhook receiver.
- A durable database: SQLite on a free host is wiped on restart.
- PII masking covers phone numbers and emails only. Names and addresses stay in our own
  database and console; nothing is sent to a third-party AI because no LLM is used.
