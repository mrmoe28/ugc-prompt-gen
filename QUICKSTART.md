# Quick Start: Market-Ready Baseline

## What is now included
- API key authentication (`X-API-Key`)
- Workspace isolation on libraries/templates/chat/generation/settings
- Persistent LLM settings per workspace
- Template version history
- Usage-based plan limits (requests + prompts/month)
- Analytics endpoints (quality summary, top prompts, feedback)
- Docker packaging (`docker-compose.yml`)

## Run locally
```powershell
cd ugc-prompt-gen
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Backend prints the default key on startup. Set it in frontend Settings (`Workspace API Key`).

## Frontend
```powershell
cd frontend
npm install
npm run dev
```

## Auth example (PowerShell)
```powershell
$key = "ugc-dev-key-change-me"
Invoke-RestMethod -Method Get -Uri "http://localhost:8000/settings" -Headers @{ "X-API-Key" = $key }
```

## Key new endpoints
- `GET /billing/usage`
- `GET /billing/subscription`
- `POST /billing/stripe/checkout-session`
- `POST /billing/stripe/portal-session`
- `POST /billing/stripe/cancel`
- `POST /billing/stripe/webhook`
- `POST /analytics/feedback`
- `GET /analytics/summary`
- `GET /analytics/top-prompts`
- `GET /templates/{template_id}/versions`

## Docker
```powershell
docker compose up --build
```

## Notes
- Existing SQLite data is auto-migrated with lightweight column adds.
- If you hit schema conflicts from old local DB state, back up and recreate `ugc_prompt_gen.db`.
- Stripe requires `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `STRIPE_PRICE_PRO`, and `STRIPE_PRICE_TEAM`.
