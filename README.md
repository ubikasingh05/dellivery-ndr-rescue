# Dellivery NDR Rescue

An agent that contacts customers after a failed delivery and writes the outcome back to the TMS.

**Status:** TMS client, conversation agent (English, Hinglish, Hindi, Tamil) and eval hooks work.
Not built yet: web chat, ops console, reminder, NDR polling.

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
