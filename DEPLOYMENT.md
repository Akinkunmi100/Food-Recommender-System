# Deploying NaijaFood AI

## Production Requirements

- Docker Engine and Docker Compose
- A DNS name and HTTPS reverse proxy such as Caddy, Nginx, or a cloud load balancer
- Strong production secrets
- Provider credentials for any enabled payment, email, LLM, or WhatsApp integrations

Copy the root template and set every required value:

```bash
cp .env.example .env
openssl rand -hex 32
```

At minimum, replace:

```env
POSTGRES_PASSWORD=replace-with-a-strong-password
JWT_SECRET_KEY=replace-with-openssl-output
CORS_ORIGINS=https://food.example.com
PAYMENT_CALLBACK_ORIGINS=https://food.example.com
NEXT_PUBLIC_API_URL=https://api.food.example.com/api/v1
```

## Start Production

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml config --quiet
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d
docker compose -f docker-compose.yml -f docker-compose.prod.yml exec backend python -m scripts.seed_db
```

The backend container runs database migrations before starting Uvicorn. The seed
command is idempotent and should only be run when initial catalogue data is needed.

The production override:

- requires explicit production secrets
- sets `APP_ENV=production`
- disables development debug mode
- removes the backend source-code bind mount
- does not publish PostgreSQL or Redis ports

Frontend and backend ports remain published for a reverse proxy. Restrict them with
host firewall rules or change their Compose bindings for your infrastructure.

## Health and Operations

```bash
curl https://api.food.example.com/health
curl https://api.food.example.com/health/ready
docker compose -f docker-compose.yml -f docker-compose.prod.yml logs -f backend
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
```

`/health/ready` checks PostgreSQL and Redis. Treat a non-200 response as not ready
for traffic.

## Payment Webhooks

Configure provider dashboards to call:

```text
https://api.food.example.com/api/v1/webhooks/stripe
https://api.food.example.com/api/v1/webhooks/paystack
```

Set `STRIPE_WEBHOOK_SECRET` and `PAYSTACK_SECRET_KEY`. The API rejects unsigned or
invalid webhook payloads.

## Email, WhatsApp, and Monitoring

- Set `RESEND_API_KEY` and `EMAIL_FROM` for verification/reset email delivery.
- Set Twilio credentials and configure its webhook to `/api/v1/whatsapp/webhook`.
- Set `SENTRY_DSN` for server error monitoring.
- Set `ADMIN_EMAILS` to a comma-separated allowlist or mark admin users in the database.

## Backups and Updates

Back up the `postgres_data` volume or use managed PostgreSQL snapshots before updates.

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d
```

Migrations run automatically during backend startup. Review new migrations before
deploying and keep a tested database restore procedure.
