# Vaani

Two people who speak different languages (Telugu, Hindi, English) talk through their phones. One holds a button and speaks; the other hears it translated and spoken aloud, and both see a transcript. Powered by Sarvam AI.

## Setup

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements-dev.txt
```

Copy the example settings and fill in the secrets:

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

Set `SARVAM_API_KEY` and `TOKEN_SECRET` in `.env`. Never commit `.env`.

## Run

```bash
uvicorn app.main:app --reload
```

Run a single worker only: rooms, connections and turns live in memory.

- App: http://localhost:8000
- API docs: http://localhost:8000/docs

## Test

```bash
pytest
node --test tests/js/
```

Tests never call the real Sarvam API.
