# Architecture (planned)

TMS (polling) -> orchestrator -> web chat -> TMS write-back -> ops console

## Decisions
- The LLM reads the customer's message and returns structured data. Code decides what gets written.
- Reads are retried. Writes are checked against TMS state before any resend.
- Rate limit is tracked per TMS API key.
- PII is masked before logs and LLM calls.
