# 🍛 NaijaFood AI — Nigerian Food Recommender

<div align="center">

**A culturally intelligent, medically aware, trend-conscious Nigerian food recommendation system.**

*200+ dishes · 6 geopolitical regions · AI-powered · Diaspora-aware*

[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green?logo=fastapi)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-16-black?logo=next.js)](https://nextjs.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue?logo=postgresql)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-blue?logo=docker)](https://docker.com)

</div>

---

## 📋 Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Quick Start with Docker](#quick-start-with-docker)
  - [Local Development Setup](#local-development-setup)
- [Environment Variables](#environment-variables)
- [API Reference](#api-reference)
- [Frontend Pages](#frontend-pages)
- [Mobile App](#mobile-app)
- [Running Tests](#running-tests)
- [Deployment](#deployment)
- [Tech Stack](#tech-stack)
- [Contributing](#contributing)

---

## Overview

NaijaFood AI is a full-stack food recommendation platform built specifically for Nigerians and the African diaspora. It goes far beyond a recipe database — it understands:

- Your **health goals** (weight loss, muscle gain, managing diabetes or hypertension)
- Your **regional food identity** (Yoruba, Igbo, Hausa/Fulani, Efik, Ijaw, Middle Belt)
- Your **eating patterns** — detecting repetition and nudging you toward variety
- **Current food trends** on Nigerian Twitter/X and TikTok
- **Where you live** — with diaspora substitution for 20+ hard-to-find ingredients in UK, US, and Canada

---

## Key Features

| Feature | Description |
|---------|-------------|
| 🧠 **AI Recommendations** | Multi-signal engine combining collaborative filtering, content-based embeddings, and an anti-repetition filter |
| 🌍 **Regional Intelligence** | 6 geopolitical regions with authentic dishes, preparation methods, and serving traditions |
| 🏥 **Medical Awareness** | Condition-aware filtering for diabetes, hypertension, sickle cell, kidney disease, etc. |
| 🔄 **Anti-Repetition Engine** | Tracks eating fingerprints and flags dish/method/category repetition |
| 📊 **Variety Score** | Gamified 0–100 score ranking users from "Creature of Habit" to "Food Adventurer" |
| 🌐 **Diaspora Mode** | Ingredient substitution engine for African grocery shopping in UK, US, Canada |
| 📅 **7-Day Meal Planner** | Auto-diversified weekly plan with calorie/protein/sodium targets |
| 🤖 **LLM Integration** | Supports Gemini 2.0 Flash, OpenAI GPT-4o, and local Ollama models |
| 📱 **Mobile App** | Full React Native (Expo) app with 5 screens |
| 💳 **Payment Support** | Stripe (global) and Paystack (Nigerian) with server-side webhook verification |
| 🔐 **Auth** | JWT-based auth with email verification, bcrypt password hashing |
| 📡 **WhatsApp Bot** | Get recommendations via WhatsApp message |

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                        Clients                          │
│   Next.js Web App   │  React Native App  │  WhatsApp   │
└──────────┬──────────┴────────┬───────────┴──────┬───────┘
           │                  │                   │
           └──────────────────▼───────────────────┘
                    ┌──────────────────┐
                    │  FastAPI Backend │
                    │  (Python 3.11)   │
                    └────────┬─────────┘
           ┌─────────────────┼────────────────────┐
           │                 │                    │
    ┌──────▼──────┐  ┌───────▼──────┐  ┌─────────▼──────┐
    │ PostgreSQL  │  │    Redis     │  │   LLM APIs     │
    │ + pgvector  │  │  (Caching)   │  │ (Gemini/OpenAI)│
    └─────────────┘  └──────────────┘  └────────────────┘
```

The system uses a multi-signal recommendation algorithm:

```
Score = 0.40 × Health Match
      + 0.30 × (1 - Repetition Penalty)
      + 0.15 × Collaborative Filtering
      + 0.10 × Trend Boost
      + 0.05 × Embedding Similarity
```

---

## Project Structure

```
Food Recommender/
├── backend/                    # FastAPI backend
│   ├── app/
│   │   ├── api/v1/endpoints/   # Route handlers (users, dishes, recs, ...)
│   │   ├── core/               # Config, DB, deps, auth
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   └── services/           # Business logic
│   │       ├── recommendation_engine.py
│   │       ├── repetition_detection.py
│   │       ├── variety_score_service.py
│   │       ├── llm_service.py          # Multi-LLM orchestrator
│   │       ├── cache_service.py        # Redis caching
│   │       ├── email_service.py        # Email verification
│   │       ├── payment_service.py      # Stripe + Paystack
│   │       └── diaspora_service.py     # Ingredient substitution
│   ├── alembic/                # Database migrations
│   ├── tests/                  # pytest tests
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
│
├── frontend/                   # Next.js 16 web app
│   ├── src/
│   │   ├── app/                # App Router pages
│   │   │   ├── page.tsx        # Home / dish discovery
│   │   │   ├── meal-plan/      # 7-day meal planner
│   │   │   ├── diaspora/       # Ingredient substitution
│   │   │   ├── pricing/        # Subscription plans
│   │   │   ├── community/      # Recipe submission
│   │   │   ├── profile/        # User preferences & variety score
│   │   │   └── dish/[id]/      # Dish detail + AI recipe
│   │   └── components/         # Shared UI components
│   ├── tests-e2e/              # Playwright E2E tests
│   ├── Dockerfile
│   └── .env.example
│
├── mobile/                     # React Native (Expo) app
│   ├── src/
│   │   ├── screens/            # HomeScreen, LoginScreen, ...
│   │   └── api.ts              # Typed API client
│   └── App.tsx                 # Navigation & auth orchestration
│
├── docker-compose.yml          # Full stack orchestration
├── DEPLOYMENT.md               # Deployment instructions
└── README.md                   # This file
```

---

## Getting Started

### Prerequisites

| Tool | Version | Required For |
|------|---------|-------------|
| [Docker Desktop](https://docker.com) | ≥ 4.x | Full stack via `docker-compose` |
| [Python](https://python.org) | 3.11+ | Backend local dev |
| [Node.js](https://nodejs.org) | 18+ | Frontend local dev |
| [npm](https://npmjs.com) | 9+ | Frontend dependencies |

### Quick Start with Docker

The easiest way to run the entire stack (backend + frontend + PostgreSQL + Redis):

```bash
# 1. Clone the project
git clone <your-repo-url>
cd "Food Recommender"

# 2. Copy and fill in environment variables
cp backend/.env.example backend/.env

# 3. Start everything
docker compose up --build
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8000 |
| API Docs (dev only) | http://localhost:8000/docs |

### Local Development Setup

**Backend:**

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\activate        # Windows
source venv/bin/activate       # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment variables
cp .env.example .env
# Edit .env with your database URL, API keys, etc.

# Run database migrations
alembic upgrade head

# Start the development server
uvicorn app.main:app --reload --port 8000
```

**Frontend:**

```bash
cd frontend

# Install dependencies
npm install

# Copy and configure environment variables
cp .env.example .env.local
# Set NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1

# Start the development server
npm run dev
```

**Mobile App:**

```bash
cd mobile

# Install dependencies
npm install

# Start Expo
npx expo start
```

---

## Environment Variables

Copy `backend/.env.example` and fill in the required values. Key variables:

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | ✅ | PostgreSQL async connection URL |
| `JWT_SECRET_KEY` | ✅ | Generate with `openssl rand -hex 32` |
| `OPENAI_API_KEY` | Optional | For OpenAI GPT models |
| `GOOGLE_API_KEY` | Optional | For Gemini models (recommended) |
| `OLLAMA_BASE_URL` | Optional | For local Ollama inference |
| `STRIPE_SECRET_KEY` | Optional | For global payments |
| `PAYSTACK_SECRET_KEY` | Optional | For Nigerian payments |
| `REDIS_URL` | Optional | Defaults to `redis://localhost:6379/0` |

> **Security note:** `JWT_SECRET_KEY` is automatically generated in development but will raise a startup error in production if not explicitly set.

---

## API Reference

The full interactive API documentation is available at `http://localhost:8000/docs` (development mode only).

### Key Endpoints

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| `POST` | `/api/v1/users/register` | Register a new account | — |
| `POST` | `/api/v1/users/login` | Log in, returns JWT | — |
| `GET` | `/api/v1/users/me` | Get your profile | ✅ |
| `GET` | `/api/v1/recommendations/daily` | Personalized daily recs | ✅ |
| `GET` | `/api/v1/dishes/` | List all dishes (filterable) | — |
| `GET` | `/api/v1/dishes/trending` | Trending dishes | — |
| `GET` | `/api/v1/dishes/{id}` | Dish detail | — |
| `POST` | `/api/v1/kitchen/match` | Match dishes to your ingredients | ✅ |
| `GET` | `/api/v1/variety/score` | Get your Variety Score | ✅ |
| `GET` | `/api/v1/features/meal-plan` | Generate a 7-day meal plan | ✅ |
| `POST` | `/api/v1/features/diaspora-substitute` | Get ingredient substitutions | — |
| `GET` | `/api/v1/features/recipe/{dish_name}` | AI-generated recipe | — |
| `POST` | `/api/v1/community/submit` | Submit a community recipe | ✅ |
| `POST` | `/api/v1/webhooks/stripe` | Stripe payment webhook | — |
| `POST` | `/api/v1/webhooks/paystack` | Paystack payment webhook | — |
| `GET` | `/health` | System health check | — |

---

## Frontend Pages

| Route | Description |
|-------|-------------|
| `/` | Home — featured dishes, regional browsing, trending |
| `/dish/[id]` | Dish detail with AI-generated recipe and full nutritional info |
| `/meal-plan` | 7-day auto-diversified meal planner with macro tracking |
| `/diaspora` | Ingredient substitution tool for UK/US/Canada shoppers |
| `/pricing` | Subscription plans with Stripe and Paystack checkout |
| `/community` | 3-step community recipe submission wizard |
| `/profile` | Variety Score dashboard, dietary preferences, account settings |

---

## Mobile App

The **Expo (React Native)** mobile app at `./mobile` includes 5 screens:

| Screen | Description |
|--------|-------------|
| **Home** | Daily recommendation feed with variety score badge |
| **Kitchen** | Tap ingredients you have → get matched dishes |
| **Profile** | View variety stats, update preferences, log out |
| **Login** | JWT-based email + password authentication |
| **Onboarding** | 3-step goal + diet restriction + novelty gradient setup |

```bash
cd mobile
npx expo start        # Scan with Expo Go on your phone
npx expo run:android  # Build for Android
npx expo run:ios      # Build for iOS (macOS only)
```

---

## Running Tests

**Backend (pytest):**

```bash
cd backend
pytest -v                   # Run all tests
pytest tests/test_api.py    # Integration tests only
pytest tests/test_services.py # Unit tests only
```

**Frontend (Jest):**

```bash
cd frontend
npm run test          # Run unit tests (Jest)
npm run test:watch    # Watch mode
```

**End-to-End (Playwright):**

```bash
cd frontend
npm run test:e2e                    # Headless Chromium
npx playwright test --ui            # Visual interactive mode
npx playwright show-report          # View last HTML report
```

**CI (GitHub Actions):**

Push to `main` or `develop` and the `.github/workflows/ci.yml` pipeline runs automatically:
- ✅ Backend: pytest + ruff linting (with real Postgres + Redis services)
- ✅ Frontend: ESLint + Next.js build check
- ✅ Docker: Image build validation on `main`

---

## Deployment

See [`DEPLOYMENT.md`](./DEPLOYMENT.md) for full instructions.

**Quick deploy with Docker Compose (production):**

```bash
# Generate a secret key
openssl rand -hex 32

# Set environment variables in backend/.env
# (particularly JWT_SECRET_KEY, DATABASE_URL, OPENAI_API_KEY or GOOGLE_API_KEY)

# Start in production mode
APP_ENV=production docker compose up -d

# Run migrations
docker compose exec backend alembic upgrade head
```

**Cloud deployment options:**
- **Railway** — `railway up` (simplest, supports Postgres + Redis add-ons)
- **Render** — Deploy via `render.yaml` (free tier available)
- **AWS/GCP** — Use the Docker images with ECS/Cloud Run + RDS/Cloud SQL

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Backend API** | FastAPI 0.115, Python 3.11, Uvicorn |
| **Database** | PostgreSQL 16 + `pgvector` (vector similarity search) |
| **ORM & Migrations** | SQLAlchemy 2.0 (async), Alembic |
| **Caching** | Redis 7 (via `redis-py` async) |
| **Auth** | JWT (`python-jose`), bcrypt (`passlib`) |
| **AI / LLM** | OpenAI, Google Gemini, Ollama (local), `sentence-transformers` |
| **Frontend** | Next.js 16 (App Router), TypeScript, CSS Modules |
| **Mobile** | React Native, Expo SDK 52 |
| **Payments** | Stripe, Paystack |
| **Testing** | pytest, `@testing-library/react`, Playwright |
| **CI/CD** | GitHub Actions |
| **Containerisation** | Docker, Docker Compose |
| **Rate Limiting** | `slowapi` |
| **Monitoring** | Sentry SDK (`sentry-sdk[fastapi]`), structured `logging` |

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/my-feature`
3. Make your changes
4. Run the test suite: `pytest -v` in `backend/`, `npm test` in `frontend/`
5. Submit a pull request against `develop`

Please follow the existing code style — `ruff` for Python, ESLint for TypeScript.

---

<div align="center">

Made with ❤️ for Nigerian food culture

*"Chop life, no let life chop you"* 🇳🇬

</div>
