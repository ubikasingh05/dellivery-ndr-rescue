# Architecture (planned)

TMS (polling) -> orchestrator -> web chat -> TMS write-back -> ops console

## Decisions
- The LLM reads the customer's message and returns structured data. Code decides what gets written.
- Every write carries an Idempotency-Key, so retries are safe. The database will allow one re-attempt per NDR, so a changed slot cannot book a second one.
- Rate limit is tracked per TMS API key.
- PII is masked before logs and LLM calls.
