"""Dish model — the system's core food entity."""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text,
    Enum as SAEnum
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.enums import (
    Region, DishCategory, Difficulty, TrendStatus
)


class Dish(Base):
    """Nigerian dish with full nutritional, cultural, and trend data."""

    __tablename__ = "dishes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name_english = Column(String(255), nullable=False, index=True)
    name_yoruba = Column(String(255), nullable=True)
    name_igbo = Column(String(255), nullable=True)
    name_hausa = Column(String(255), nullable=True)
    name_pidgin = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    image_url = Column(String(512), nullable=True)

    # Classification
    region = Column(SAEnum(Region), nullable=False, index=True)
    meal_timings = Column(ARRAY(String), nullable=False, default=list)
    cooking_methods = Column(ARRAY(String), nullable=False, default=list)
    base_category = Column(SAEnum(DishCategory), nullable=False)
    difficulty = Column(SAEnum(Difficulty), nullable=False, default=Difficulty.MEDIUM)

    # Preparation
    prep_time_minutes = Column(Integer, nullable=True)
    cook_time_minutes = Column(Integer, nullable=True)
    serving_size_grams = Column(Integer, nullable=True)
    instructions = Column(JSONB, nullable=True)  # [{step: 1, text: "..."}, ...]

    # Nutrition
    calories_per_serving = Column(Integer, nullable=True)
    protein_g = Column(Float, nullable=True)
    carbs_g = Column(Float, nullable=True)
    fat_g = Column(Float, nullable=True)
    fiber_g = Column(Float, nullable=True)
    iron_mg = Column(Float, nullable=True)
    folate_mcg = Column(Float, nullable=True)
    vitamin_a_mcg = Column(Float, nullable=True)
    glycemic_index_estimate = Column(Integer, nullable=True)
    sodium_mg = Column(Float, nullable=True)
    potassium_mg = Column(Float, nullable=True)
    allergen_flags = Column(ARRAY(String), nullable=False, default=list)
    is_nutritionist_verified = Column(Boolean, default=False)

    # Anti-repetition fields
    flavor_profile = Column(Vector(6), nullable=True)  # [spicy, smoky, mild, fermented, sweet, umami]
    embedding = Column(Vector(384), nullable=True)  # semantic dish representation
    novelty_score = Column(Integer, nullable=True, default=3)  # 1=staple, 5=rare
    variety_swap_ids = Column(ARRAY(UUID(as_uuid=True)), nullable=True, default=list)
    nutritional_complement_ids = Column(ARRAY(UUID(as_uuid=True)), nullable=True, default=list)

    # Trend
    trend_status = Column(SAEnum(TrendStatus), default=TrendStatus.CLASSIC)
    trend_score = Column(Float, default=0.5)  # 0.0–1.0, updated weekly

    # Meta
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    dish_ingredients = relationship("DishIngredient", back_populates="dish", cascade="all, delete-orphan")
    equivalences = relationship("EquivalenceMap", back_populates="nigerian_dish", cascade="all, delete-orphan")
    meal_history_entries = relationship("MealHistory", back_populates="dish")

    def __repr__(self):
        return f"<Dish {self.name_english} ({self.region.value})>"
