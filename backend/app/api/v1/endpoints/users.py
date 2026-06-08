"""User endpoints — registration, login, onboarding, and profile."""

from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.meal_history import EatingFingerprint, VarietyScore
from app.models.enums import VarietyRank
from app.schemas.schemas import (
    UserCreate, UserOnboarding, UserResponse, VarietyScoreResponse, Token
)
from app.services.auth_service import hash_password, verify_password, create_access_token
from app.services.email_service import send_verification_email, verify_email_token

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
async def register_user(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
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
async def login(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    """Authenticate user and return JWT token."""
    result = await db.execute(select(User).where(User.email == user_in.email))
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not verify_password(user_in.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    user.last_login = datetime.utcnow()
    await db.flush()

    token = create_access_token(data={"sub": str(user.id)})
    return Token(access_token=token)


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
    current_user.novelty_gradient = onboarding.novelty_gradient
    current_user.daily_calorie_target = onboarding.daily_calorie_target
    current_user.spice_tolerance = onboarding.spice_tolerance

    await db.flush()
    await db.refresh(current_user)
    return current_user


@router.get("/me", response_model=UserResponse)
async def get_profile(current_user: User = Depends(get_current_user)):
    """Get current user profile."""
    return current_user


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
