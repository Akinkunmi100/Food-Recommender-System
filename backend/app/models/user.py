"""User model with health profile, preferences, and novelty gradient."""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime,
    Enum as SAEnum
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.enums import HealthGoal, NoveltyGradient


class User(Base):
    """User with dietary profile, health conditions, and personalization settings."""

    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=True)  # nullable for social login
    full_name = Column(String(255), nullable=True)
    phone_number = Column(String(20), nullable=True)
    whatsapp_number = Column(String(20), nullable=True, index=True)

    # Preferences (set during onboarding)
    health_goal = Column(SAEnum(HealthGoal), nullable=True)
    dietary_restrictions = Column(ARRAY(String), nullable=False, default=list)
    preferred_regions = Column(ARRAY(String), nullable=False, default=list)
    medical_conditions = Column(ARRAY(String), nullable=False, default=list)
    allergens = Column(ARRAY(String), nullable=False, default=list)

    # Personalization
    daily_calorie_target = Column(Integer, nullable=True, default=2000)
    spice_tolerance = Column(Float, nullable=True, default=0.5)  # 0.0–1.0
    cooking_skill = Column(String(20), nullable=True, default="intermediate")
    max_prep_time_minutes = Column(Integer, nullable=True, default=60)
    language_preference = Column(String(10), default="en")  # "en" or "pcm" (pidgin)

    # Anti-repetition
    novelty_gradient = Column(
        SAEnum(NoveltyGradient), default=NoveltyGradient.BALANCED
    )
    adventure_mode_until = Column(DateTime, nullable=True)

    # Auth
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False, nullable=False)
    is_premium = Column(Boolean, default=False)
    subscription_plan = Column(String(20), default="free", nullable=False)
    subscription_provider = Column(String(20), nullable=True)
    subscription_reference = Column(String(255), nullable=True, index=True)
    subscription_status = Column(String(30), default="inactive", nullable=False)
    subscription_expires_at = Column(DateTime, nullable=True)
    email_verified = Column(Boolean, default=False)
    auth_provider = Column(String(50), nullable=True, default="email")  # email, google, apple
    supabase_uid = Column(String(255), nullable=True, unique=True)

    # Meta
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    # Relationships
    meal_history = relationship("MealHistory", back_populates="user", cascade="all, delete-orphan")
    eating_fingerprint = relationship("EatingFingerprint", back_populates="user", uselist=False, cascade="all, delete-orphan")
    variety_score = relationship("VarietyScore", back_populates="user", uselist=False, cascade="all, delete-orphan")
    repetition_flags = relationship("RepetitionFlag", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User {self.email}>"
