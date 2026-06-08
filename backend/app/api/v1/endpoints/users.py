"""User endpoints — registration, login, onboarding, and profile."""

from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.meal_history import EatingFingerprint, MealHistory, VarietyScore
from app.models.productivity import PantryItem, SavedMealPlan
from app.models.enums import VarietyRank
from app.schemas.schemas import (
    AccountDeleteRequest, PasswordChange, PasswordResetConfirm,
    PasswordResetRequest, RefreshTokenRequest, UserCreate, UserLogin,
    UserOnboarding, UserProfileUpdate, UserResponse, VarietyScoreResponse, Token,
)
from app.services.auth_service import (
    create_access_token, create_refresh_token, decode_access_token,
    hash_password, verify_password,
)
from app.services.email_service import (
    consume_password_reset_token,
    send_password_reset_email,
    send_verification_email,
    verify_email_token,
)
from app.services.cache_service import cache_delete_pattern, cache_set
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.deps import security

router = APIRouter()


@router.post("/request-verification", status_code=202)
async def request_verification(
    current_user: User = Depends(get_current_user)
):
    """Request a verification email."""
    if current_user.email_verified:
        raise HTTPException(status_code=400, detail="Email is already verified")
    
    await send_verification_email(current_user.email)
    return {"message": "Verification email sent"}


@router.get("/verify-email")
async def verify_email(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Verify an email token."""
    email = await verify_email_token(token)
    if not email:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
        
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    user.email_verified = True
    await db.flush()
    return {"message": "Email verified successfully"}


@router.post("/register", response_model=UserResponse, status_code=201)
@limiter.limit(settings.RATE_LIMIT_DEFAULT)
async def register_user(
    request: Request,
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """Register a new user with email and password."""
    existing = await db.execute(select(User).where(User.email == user_in.email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        email=user_in.email,
        hashed_password=hash_password(user_in.password),
        full_name=user_in.full_name,
    )
    db.add(user)
    await db.flush()

    # Auto-create anti-repetition profile
    db.add(EatingFingerprint(user_id=user.id))
    db.add(VarietyScore(
        user_id=user.id, current_score=50, rank_label=VarietyRank.CURIOUS_COOK
    ))
    await db.flush()
    await db.refresh(user)
    return user


@router.post("/login", response_model=Token)
@limiter.limit(settings.RATE_LIMIT_DEFAULT)
async def login(
    request: Request,
    user_in: UserLogin,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate user and return JWT token."""
    result = await db.execute(select(User).where(User.email == user_in.email))
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(user_in.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user.last_login = datetime.utcnow()
    await db.flush()

    token_data = {"sub": str(user.id)}
    return Token(
        access_token=create_access_token(data=token_data),
        refresh_token=create_refresh_token(data=token_data),
    )


@router.post("/refresh", response_model=Token)
@limiter.limit(settings.RATE_LIMIT_DEFAULT)
async def refresh_access_token(
    request: Request,
    token_request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Exchange a valid refresh token for a new token pair."""
    payload = decode_access_token(token_request.refresh_token, expected_type="refresh")
    if not payload or not payload.get("sub"):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")
    result = await db.execute(select(User).where(User.id == UUID(payload["sub"])))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    token_data = {"sub": str(user.id)}
    return Token(
        access_token=create_access_token(data=token_data),
        refresh_token=create_refresh_token(data=token_data),
    )


@router.post("/logout", status_code=204)
async def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    current_user: User = Depends(get_current_user),
):
    """Revoke the presented access token."""
    payload = decode_access_token(credentials.credentials)
    if payload and payload.get("jti"):
        await cache_set(
            f"revoked-token:{payload['jti']}",
            True,
            settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )


@router.post("/password-reset/request", status_code=202)
@limiter.limit(settings.RATE_LIMIT_DEFAULT)
async def request_password_reset(
    request: Request,
    reset_request: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
):
    """Request a reset without revealing whether an account exists."""
    result = await db.execute(select(User).where(User.email == str(reset_request.email)))
    user = result.scalar_one_or_none()
    if user:
        await send_password_reset_email(user.email)
    return {"message": "If the account exists, a reset email has been sent"}


@router.post("/password-reset/confirm", status_code=204)
async def confirm_password_reset(
    reset: PasswordResetConfirm,
    db: AsyncSession = Depends(get_db),
):
    """Reset a password with a single-use token."""
    email = await consume_password_reset_token(reset.token)
    if not email:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    user.hashed_password = hash_password(reset.new_password)
    await db.flush()


@router.post("/onboarding", response_model=UserResponse)
async def complete_onboarding(
    onboarding: UserOnboarding,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Complete the 5-step onboarding quiz (requires auth)."""
    current_user.health_goal = onboarding.health_goal
    current_user.dietary_restrictions = onboarding.dietary_restrictions
    current_user.preferred_regions = onboarding.preferred_regions
    current_user.medical_conditions = onboarding.medical_conditions
    current_user.allergens = onboarding.allergens
    current_user.novelty_gradient = onboarding.novelty_gradient
    current_user.daily_calorie_target = onboarding.daily_calorie_target
    current_user.spice_tolerance = onboarding.spice_tolerance

    await db.flush()
    await db.refresh(current_user)
    await cache_delete_pattern(f"recs:{current_user.id}:*")
    return current_user


@router.get("/me", response_model=UserResponse)
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get current user profile."""
    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_profile(
    profile: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update editable profile and personalization fields."""
    for field, value in profile.model_dump(exclude_unset=True).items():
        setattr(current_user, field, value)
    await db.flush()
    await db.refresh(current_user)
    await cache_delete_pattern(f"recs:{current_user.id}:*")
    return current_user


@router.post("/me/change-password", status_code=204)
async def change_password(
    change: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Change the authenticated user's password."""
    if not current_user.hashed_password or not verify_password(
        change.current_password, current_user.hashed_password
    ):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.hashed_password = hash_password(change.new_password)
    await db.flush()


@router.get("/me/export")
async def export_account(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Export the user's account, preferences, history, pantry, and saved plans."""
    history = (
        await db.execute(
            select(MealHistory)
            .where(MealHistory.user_id == current_user.id)
            .order_by(MealHistory.timestamp.desc())
        )
    ).scalars().all()
    pantry = (
        await db.execute(
            select(PantryItem).where(PantryItem.user_id == current_user.id)
        )
    ).scalars().all()
    saved_plans = (
        await db.execute(
            select(SavedMealPlan).where(SavedMealPlan.user_id == current_user.id)
        )
    ).scalars().all()
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "full_name": current_user.full_name,
        "preferences": {
            "health_goal": current_user.health_goal.value if current_user.health_goal else None,
            "dietary_restrictions": current_user.dietary_restrictions,
            "preferred_regions": current_user.preferred_regions,
            "medical_conditions": current_user.medical_conditions,
            "allergens": current_user.allergens,
            "novelty_gradient": current_user.novelty_gradient.value,
        },
        "meal_history": [
            {
                "dish_id": entry.dish_id,
                "interaction_type": entry.interaction_type,
                "source": entry.source,
                "meal_slot": entry.meal_slot,
                "rating": entry.rating,
                "timestamp": entry.timestamp,
            }
            for entry in history
        ],
        "pantry": [
            {
                "name": item.name,
                "quantity": item.quantity,
                "unit": item.unit,
                "expires_at": item.expires_at,
            }
            for item in pantry
        ],
        "saved_meal_plans": [
            {
                "name": plan.name,
                "plan": plan.plan,
                "created_at": plan.created_at,
            }
            for plan in saved_plans
        ],
        "created_at": current_user.created_at.isoformat(),
    }


@router.delete("/me", status_code=204)
async def delete_account(
    request: AccountDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Permanently delete the authenticated account and related data."""
    if not current_user.hashed_password or not verify_password(
        request.password, current_user.hashed_password
    ):
        raise HTTPException(status_code=400, detail="Password is incorrect")
    await db.delete(current_user)


@router.get("/me/variety-score", response_model=VarietyScoreResponse)
async def get_my_variety_score(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current user's Variety Score and rank."""
    result = await db.execute(
        select(VarietyScore).where(VarietyScore.user_id == current_user.id)
    )
    score = result.scalar_one_or_none()
    if not score:
        raise HTTPException(status_code=404, detail="Variety score not found")
    return score
