# NaijaFood AI

NaijaFood AI is a full-stack Nigerian food recommendation platform. It combines
health-aware safety filters, regional preferences, eating-history signals,
anti-repetition scoring, kitchen matching, and curated trend scores.

The repository includes:

- FastAPI API with PostgreSQL, pgvector, Redis, Alembic, JWT auth, RBAC, and payments
- Next.js 16 web app
- Expo 55 mobile app
- Docker Compose development and production configurations
- Seed data for 65+ dishes, 75+ ingredients, and 23 equivalence pairings

## Implemented Features

- Personalized and cached daily recommendations
- Hard allergen, dietary-restriction, and supported medical-condition filters
- Meal history, ratings, favorites, repetition alerts, and variety scoring
- Persistent pantry, kitchen matching, shopping-list generation, and saved meal plans
- Nutrition summaries and Nigerian-to-international food equivalence explorer
- Premium-gated meal planning, AI recipe generation, and ingredient parsing
- Community recipe submission with persistent admin moderation
- Stripe and Paystack subscriptions with verified webhooks
- Email verification, password reset, refresh tokens, logout revocation, account export/delete
- Admin metrics, Sentry integration, rate limiting, request IDs, and readiness checks
- Twilio WhatsApp webhook verification

Trend scores are curated or updated through SerpAPI when configured. The application
does not directly scrape Twitter/X or TikTok. Medical filtering is decision support,
not medical advice.

## Quick Start

Requirements: Docker Desktop with Docker Compose.

```bash
git clone https://github.com/Akinkunmi100/Food-Recommender-System.git
cd Food-Recommender-System
docker compose up --build -d
docker compose exec backend python -m scripts.seed_db
```

The backend entrypoint automatically runs `alembic upgrade head`.

| Service | URL |
|---|---|
| Web app | http://localhost:3000 |
| API | http://localhost:8000 |
| API docs in development | http://localhost:8000/docs |
| Readiness check | http://localhost:8000/health/ready |

## Local Development

Backend:

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed_db
uvicorn app.main:app --reload
```

Optional local semantic embeddings:

```bash
pip install -r requirements-ml.txt
python -m scripts.embed_data
```

Frontend:

```bash
cd frontend
npm ci
npm run dev
```

Mobile:

```bash
cd mobile
npm ci
npm start
```

Set `EXPO_PUBLIC_API_URL` to an API URL reachable from the device. Android emulators
default to `http://10.0.2.2:8000/api/v1`.

## Important API Routes

| Route | Purpose |
|---|---|
| `POST /api/v1/users/register` | Create account |
| `POST /api/v1/users/login` | Get access and refresh tokens |
| `PATCH /api/v1/users/me` | Update profile and preferences |
| `GET /api/v1/recommendations/daily` | Personalized recommendations |
| `POST /api/v1/kitchen/match` | Match dishes to supplied ingredients |
| `GET /api/v1/meal-plan` | Generate a premium meal plan |
| `/api/v1/productivity/*` | Pantry, plans, shopping list, favorites, nutrition |
| `GET /api/v1/equivalences/` | Browse food equivalences |
| `/api/v1/community/*` | Submit and moderate community recipes |
| `GET /api/v1/admin/stats` | Admin operational metrics |

Interactive OpenAPI documentation contains the complete route list in development.

## Tests

```bash
# Backend
cd backend
ruff check app tests scripts alembic/versions
pytest tests -v

# Frontend
cd frontend
npm run lint
npm test
npm run build
npm run test:e2e

# Mobile
cd mobile
npm run typecheck
```

GitHub Actions runs backend tests and migrations, frontend lint/tests/build/audit,
mobile type checking/audit, and Docker image builds.

## Deployment

See [DEPLOYMENT.md](./DEPLOYMENT.md). Production requires explicit database, JWT,
CORS, payment-callback, and frontend API values. Database and Redis ports are not
published by the production Compose override.

## Current External-Integration Backlog

These require product decisions or third-party infrastructure and are intentionally
not represented as completed features:

- Push/email meal reminders and expiring-pantry notifications
- Household profiles and shared pantries
- Grocery delivery/provider integrations
- Nutritionist review workflow and expanded clinical rule validation
- Full UI localization beyond the current English/Pidgin preference field
- Production analytics dashboards and automated model-quality evaluation
