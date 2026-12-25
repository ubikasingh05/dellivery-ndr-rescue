# Dellivery NDR Rescue

## LiveLink: https://dellivery-ndr-rescue-7f5n.onrender.com/


An agent that contacts customers after a failed delivery and writes the outcome back to the TMS.

Includes a TMS client, a conversation agent (English, Hinglish, Hindi, Tamil), eval hooks,
a customer web chat, an ops console, one reminder and NDR polling.

## Use it

- `/` is the ops console. Set `OPS_TOKEN` on the server and enter it on the page.
- "Fetch new NDRs" (needs `TMS_API_KEY`) starts up to 5 conversations.
- "Open customer chat" shows what the customer sees at `/chat/{id}`.
- Settings are listed in `.env.example`.

## Metrics

- Contacted: conversations where a message was sent.
- Resolved: an outcome was saved to the TMS.
- Rescued %: re-attempt, address fix or prepaid, out of contacted. It does not prove delivery.
- Time to resolve: from conversation start to saved outcome.
- Cost per rescue: no LLM or paid messaging is used, so ₹0 in this prototype. Real WhatsApp would add a fee.

## Known limits

- SQLite on a free host can be wiped on restart, losing conversations.
- The chat is a web stand-in for WhatsApp: the link is not sent to anyone automatically.
- The webhook is not used; NDRs are polled.

## Run

```bash
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
$env:ENABLE_EVAL_HOOKS="true"    # macOS/Linux: export ENABLE_EVAL_HOOKS=true
uvicorn app.main:app --reload
```

API explorer: http://localhost:8000/docs

## Test

```bash
python -m pytest
python -m scripts.evaluate path/to/sample_conversations.jsonl
```

The evaluation uses a fake TMS, and the agent's rules were written while looking at these
samples, so the score is optimistic for unseen wording.
