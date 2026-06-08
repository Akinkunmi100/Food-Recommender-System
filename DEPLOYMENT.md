# Deploying NaijaFood AI

This project is fully containerized using Docker, allowing you to deploy the entire stack (Frontend, Backend, PostgreSQL with `pgvector`, and Redis) with a single command.

## Prerequisites
- **Docker**: Installed and running on your server or local machine.
- **Docker Compose**: Usually included with Docker Desktop.

---

## 1. Environment Setup

Create a `.env` file in the root directory (`/Food Recommender`) and configure your secrets. A template looks like this:

```env
# Database & Redis (Matches docker-compose.yml)
DATABASE_URL=postgresql+asyncpg://postgres:password@db:5432/naijafood_db
REDIS_URL=redis://redis:6379/0

# Security
SECRET_KEY=generate_a_secure_random_string_here

# LLM Providers (Add at least one)
LLM_PROVIDER_CHAIN=gemini,openai,ollama,huggingface
OPENAI_API_KEY=your_openai_key
GEMINI_API_KEY=your_gemini_key
HUGGINGFACE_API_KEY=your_hf_key

# Payments
PAYSTACK_SECRET_KEY=your_paystack_test_key
STRIPE_SECRET_KEY=your_stripe_test_key

# WhatsApp (Twilio)
TWILIO_ACCOUNT_SID=your_twilio_sid
TWILIO_AUTH_TOKEN=your_twilio_token
```

---

## 2. Running the Stack

To build and start all 4 containers in the background, run:

```bash
docker-compose up --build -d
```

**Services Running:**
- Next.js Frontend: `http://localhost:3000`
- FastAPI Backend: `http://localhost:8000` (API Docs: `http://localhost:8000/docs`)
- PostgreSQL Database: Port `5432`
- Redis Cache: Port `6379`

---

## 3. Database Initialization (Migrations)

Once the containers are successfully running, you must initialize the database schema. Run the Alembic migrations inside the running backend container:

```bash
docker-compose exec backend alembic upgrade head
```

If you need to populate the initial database with ingredients and dishes, you can optionally create a seed script and run it the same way:
```bash
docker-compose exec backend python app/scripts/seed_data.py
```

---

## 4. Useful Docker Commands

- **View Backend Logs (API/Errors):**
  ```bash
  docker-compose logs -f backend
  ```
- **Stop all services:**
  ```bash
  docker-compose down
  ```
- **Rebuild after code changes:**
  ```bash
  docker-compose up --build -d
  ```

---

## Production Security Notes
1. **Change the Default Database Password**: Update `POSTGRES_PASSWORD` in `docker-compose.yml` and the `DATABASE_URL` in your `.env` file.
2. **Reverse Proxy & SSL**: For a live server, put `nginx` or `Caddy` in front of your containers to provide SSL (HTTPS) and route traffic to ports `3000` and `8000`.
3. **Persisted Volumes**: The database (`postgres_data`) and cache (`redis_data`) use persistent Docker volumes so data survives container restarts.
