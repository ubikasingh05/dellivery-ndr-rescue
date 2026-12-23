# Dellivery NDR Rescue

An agent that contacts customers after a failed delivery and writes the outcome back to the TMS.

**Status:** scaffold. Eval hooks return placeholder replies.

## Run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
ENABLE_EVAL_HOOKS=true uvicorn app.main:app --reload
```

On Windows PowerShell, run `$env:ENABLE_EVAL_HOOKS="true"` first, then the `uvicorn` command.

API explorer: http://localhost:8000/docs

## Test

```bash
python -m pytest
```
