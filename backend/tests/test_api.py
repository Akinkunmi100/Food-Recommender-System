"""Tests for health, auth, and recommendation endpoints."""

import pytest
from httpx import AsyncClient
from uuid import uuid4


# ─── Health ─────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert "app" in data
    assert "env" in data


# ─── Auth ───────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    email = f"new_user_{uuid4().hex}@naijafood.example.com"
    resp = await client.post("/api/v1/users/register", json={
        "email": email,
        "password": "securepassword",
        "full_name": "New User"
    })
    assert resp.status_code in (200, 201)
    data = resp.json()
    assert "id" in data or "email" in data


@pytest.mark.asyncio
async def test_login_user(client: AsyncClient):
    # First ensure user exists
    await client.post("/api/v1/users/register", json={
        "email": "login_test@naijafood.example.com",
        "password": "loginpassword",
    })
    resp = await client.post("/api/v1/users/login", json={
        "email": "login_test@naijafood.example.com",
        "password": "loginpassword"
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient):
    resp = await client.post("/api/v1/users/login", json={
        "email": "nobody@example.com",
        "password": "wrongpassword"
    })
    assert resp.status_code in (401, 404)


@pytest.mark.asyncio
async def test_get_profile_unauthenticated(client: AsyncClient):
    resp = await client.get("/api/v1/users/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_profile_authenticated(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/users/me")
    assert resp.status_code == 200
    data = resp.json()
    assert "email" in data
    assert "novelty_gradient" in data


# ─── Dishes ─────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_dishes(client: AsyncClient):
    resp = await client.get("/api/v1/dishes/")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_get_trending_dishes(client: AsyncClient):
    resp = await client.get("/api/v1/dishes/trending")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


# ─── Recommendations ─────────────────────────────────────────
@pytest.mark.asyncio
async def test_recommendations_require_auth(client: AsyncClient):
    resp = await client.get("/api/v1/recommendations/daily")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_authenticated_recommendations(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/recommendations/daily?limit=3")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) <= 3


# ─── Variety Score ────────────────────────────────────────────
@pytest.mark.asyncio
async def test_variety_score_authenticated(auth_client: AsyncClient):
    resp = await auth_client.get("/api/v1/users/me/variety-score")
    assert resp.status_code == 200
    data = resp.json()
    assert "current_score" in data
    assert "rank_label" in data


@pytest.mark.asyncio
async def test_admin_routes_require_authorization(client: AsyncClient):
    pending = await client.get("/api/v1/community/pending")
    create_dish = await client.post("/api/v1/dishes/", json={
        "name_english": "Audit Dish",
        "region": "yoruba",
        "meal_timings": ["lunch"],
        "cooking_methods": ["boiled"],
        "base_category": "soup",
    })

    assert pending.status_code == 401
    assert create_dish.status_code == 401


@pytest.mark.asyncio
async def test_invalid_subscription_plan_is_validation_error(auth_client: AsyncClient):
    response = await auth_client.post("/api/v1/subscribe", json={
        "plan": "not-a-plan",
        "country": "NG",
        "callback_url": "http://localhost:3000/pricing",
    })

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_rated_interaction_requires_rating(auth_client: AsyncClient):
    response = await auth_client.post("/api/v1/history/", json={
        "dish_id": str(uuid4()),
        "interaction_type": "rated",
    })

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_unsigned_stripe_webhook_is_rejected(client: AsyncClient):
    response = await client.post("/api/v1/webhooks/stripe", json={
        "type": "checkout.session.completed",
        "data": {"object": {}},
    })

    assert response.status_code in (400, 503)


@pytest.mark.asyncio
async def test_pantry_crud_is_user_owned(auth_client: AsyncClient):
    created = await auth_client.post("/api/v1/productivity/pantry", json={
        "name": f"Fresh Tomato {uuid4().hex}",
        "quantity": 4,
        "unit": "pieces",
    })
    assert created.status_code == 201
    item_id = created.json()["id"]

    listed = await auth_client.get("/api/v1/productivity/pantry")
    assert listed.status_code == 200
    assert any(item["id"] == item_id for item in listed.json())

    updated = await auth_client.patch(
        f"/api/v1/productivity/pantry/{item_id}",
        json={"quantity": 2},
    )
    assert updated.status_code == 200
    assert updated.json()["quantity"] == 2

    deleted = await auth_client.delete(f"/api/v1/productivity/pantry/{item_id}")
    assert deleted.status_code == 204


@pytest.mark.asyncio
async def test_productivity_and_admin_authorization(auth_client: AsyncClient):
    generate = await auth_client.post(
        "/api/v1/productivity/meal-plans/generate",
        json={"name": "Test plan", "days": 3},
    )
    admin = await auth_client.get("/api/v1/admin/stats")

    assert generate.status_code == 403
    assert admin.status_code == 403


@pytest.mark.asyncio
async def test_equivalence_explorer_is_public(client: AsyncClient):
    response = await client.get("/api/v1/equivalences/?limit=5")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_nutrition_summary_is_available(auth_client: AsyncClient):
    response = await auth_client.get("/api/v1/productivity/nutrition-summary?days=7")

    assert response.status_code == 200
    assert response.json()["period_days"] == 7
    assert "daily_average" in response.json()
