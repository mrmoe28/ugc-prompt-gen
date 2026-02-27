# UGC Prompt Generator

Local-first UGC prompt generator (frontend + backend).

## Backend (FastAPI)

1. Create venv and install:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and adjust if needed.

3. Run the server:

```powershell
cd ..
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

The app will auto-seed default libraries and a template on first run.

API is served at `http://localhost:8000`.
Default API key is printed on startup (`DEFAULT_API_KEY`), and all `/api/*` requests must include `X-API-Key`.

## Frontend (Vite + React)

1. Install and run:

```bash
cd frontend
npm install
npm run dev
```

2. The dev server runs at `http://localhost:5173` and proxies `/api` to backend.

## LLM

By default the backend expects a local Ollama instance at `http://localhost:11434`. Configure via `.env`:

- `LLM_PROVIDER=ollama` or `openai_compatible`
- `OLLAMA_BASE_URL`
- `OLLAMA_MODEL`
- `OPENAI_BASE_URL`
- `OPENAI_MODEL`

Use the Settings page in the frontend to test the LLM.

## Notes
- Data is stored in SQLite at `ugc_prompt_gen.db` by default (as set in `.env.example`).
- Exports available from the Generate page produce CSV/JSON files client-side.
- Multi-workspace isolation, usage limits, template version history, and analytics endpoints are enabled.
- Stripe subscription flow is available via `/billing/stripe/checkout-session`, `/billing/stripe/portal-session`, `/billing/stripe/cancel`, and `/billing/stripe/webhook`.
- Configure `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_PRO`, and `STRIPE_PRICE_TEAM` in backend `.env`.
