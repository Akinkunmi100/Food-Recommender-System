# NaijaFood AI — Backend

A culturally intelligent, medically aware, trend-conscious Nigerian food recommendation API.

## Tech Stack

- **FastAPI** — async Python web framework
- **PostgreSQL + pgvector** — relational DB with vector search
- **SQLAlchemy 2.0** — async ORM
- **Alembic** — database migrations
- **scikit-learn** — content-based recommendation engine
- **OpenAI GPT-4o-mini** — natural language features

## Setup

### 1. Create virtual environment

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
# Edit .env with your database URL, API keys, etc.
```

### 4. Set up PostgreSQL

Ensure PostgreSQL is running with the `pgvector` extension:

```sql
CREATE DATABASE naijafood;
\c naijafood
CREATE EXTENSION IF NOT EXISTS vector;
```

### 5. Run migrations

```bash
alembic upgrade head
```

### 6. Start the server

```bash
uvicorn app.main:app --reload --port 8000
```

API docs will be available at: [http://localhost:8000/docs](http://localhost:8000/docs)

## Project Structure

```
backend/
├── alembic/              # Database migrations
│   ├── env.py
│   └── versions/
├── app/
│   ├── api/v1/
│   │   ├── endpoints/
│   │   │   ├── dishes.py          # Dish CRUD & browsing
│   │   │   ├── ingredients.py     # Ingredient CRUD & search
│   │   │   ├── users.py           # Auth, onboarding, profiles
│   │   │   ├── meal_history.py    # Interaction logging
│   │   │   └── recommendations.py # 6-layer recommendation engine
│   │   └── router.py
│   ├── core/
│   │   ├── config.py      # Settings from .env
│   │   └── database.py    # Async SQLAlchemy engine
│   ├── models/
│   │   ├── dish.py         # Dish model (nutrition, flavor, trend)
│   │   ├── ingredient.py   # Ingredient + DishIngredient
│   │   ├── user.py         # User profile + preferences
│   │   ├── meal_history.py # MealHistory, EatingFingerprint, VarietyScore, RepetitionFlag
│   │   ├── equivalence.py  # Nigerian ↔ International mapping
│   │   └── enums.py        # All domain enums
│   ├── schemas/
│   │   └── schemas.py      # Pydantic request/response models
│   └── main.py             # FastAPI app entry point
├── alembic.ini
├── requirements.txt
└── .env.example
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/api/v1/dishes/` | List dishes (filter by region, nutrition, trend) |
| GET | `/api/v1/dishes/trending` | Get trending dishes |
| GET | `/api/v1/dishes/{id}` | Get dish details |
| POST | `/api/v1/dishes/` | Create dish |
| GET | `/api/v1/ingredients/` | Search ingredients |
| POST | `/api/v1/ingredients/` | Create ingredient |
| POST | `/api/v1/users/register` | Register user |
| POST | `/api/v1/users/{id}/onboarding` | Complete onboarding |
| GET | `/api/v1/users/{id}/variety-score` | Get Variety Score |
| GET | `/api/v1/recommendations/daily` | Get personalized recommendations |
| POST | `/api/v1/history/` | Log meal interaction |
| GET | `/api/v1/history/` | Get meal history |
