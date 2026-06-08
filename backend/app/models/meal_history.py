"""Anti-repetition models: MealHistory, EatingFingerprint, VarietyScore, RepetitionFlag."""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, DateTime, Text,
    Enum as SAEnum, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.enums import (
    InteractionType, InteractionSource, MealTiming,
    VarietyRank, RepetitionFlagType
)


class MealHistory(Base):
    """Tracks every user-dish interaction for anti-repetition analysis."""

    __tablename__ = "meal_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    dish_id = Column(UUID(as_uuid=True), ForeignKey("dishes.id", ondelete="CASCADE"), nullable=False, index=True)
    interaction_type = Column(SAEnum(InteractionType), nullable=False)
    source = Column(SAEnum(InteractionSource), nullable=True)
    meal_slot = Column(SAEnum(MealTiming), nullable=True)
    rating = Column(Integer, nullable=True)  # 1–5
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    user = relationship("User", back_populates="meal_history")
    dish = relationship("Dish", back_populates="meal_history_entries")

    def __repr__(self):
        return f"<MealHistory user={self.user_id} dish={self.dish_id} type={self.interaction_type.value}>"


class EatingFingerprint(Base):
    """Per-user vector representation of eating patterns, updated after every interaction."""

    __tablename__ = "eating_fingerprints"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)

    # Pattern vectors
    ingredient_frequency_vector = Column(Vector(300), nullable=True)
    flavor_profile_vector = Column(Vector(6), nullable=True)  # [spicy, smoky, mild, fermented, sweet, umami]
    region_distribution = Column(JSONB, nullable=True, default={})  # {"yoruba": 0.6, ...}
    cooking_method_distribution = Column(JSONB, nullable=True, default={})  # {"fried": 0.4, ...}
    macro_balance_vector = Column(Vector(3), nullable=True)  # [avg_carb%, avg_protein%, avg_fat%]

    # Anti-repetition metrics
    novelty_acceptance_rate = Column(Float, default=0.5)  # % of novel suggestions accepted
    interaction_count = Column(Integer, default=0)
    last_updated = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="eating_fingerprint")

    def __repr__(self):
        return f"<EatingFingerprint user={self.user_id}>"


class VarietyScore(Base):
    """Gamified diversity metric per user (0–100)."""

    __tablename__ = "variety_scores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)

    current_score = Column(Integer, default=50)  # 0–100
    score_history = Column(JSONB, nullable=True, default=[])  # [{date, score, breakdown}, ...]
    rank_label = Column(SAEnum(VarietyRank), default=VarietyRank.CURIOUS_COOK)
    last_calculated = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="variety_score")

    def __repr__(self):
        return f"<VarietyScore user={self.user_id} score={self.current_score}>"


class RepetitionFlag(Base):
    """Active repetition alerts detected by the anti-repetition engine."""

    __tablename__ = "repetition_flags"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    flag_type = Column(SAEnum(RepetitionFlagType), nullable=False)
    details = Column(JSONB, nullable=True)  # {"repeated_dish": "Jollof Rice", "count": 4}
    flagged_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="repetition_flags")

    def __repr__(self):
        return f"<RepetitionFlag user={self.user_id} type={self.flag_type.value}>"
