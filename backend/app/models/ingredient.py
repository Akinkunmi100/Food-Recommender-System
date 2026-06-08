"""Ingredient model and dish-ingredient mapping."""

import uuid
from sqlalchemy import (
    Column, String, Boolean, Float, Text, ForeignKey,
    Enum as SAEnum, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from pgvector.sqlalchemy import Vector
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.enums import IngredientCategory


class Ingredient(Base):
    """A single ingredient with multi-language synonym support."""

    __tablename__ = "ingredients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_name = Column(String(255), nullable=False, unique=True, index=True)
    synonyms = Column(ARRAY(String), nullable=False, default=list)
    yoruba_name = Column(String(255), nullable=True)
    igbo_name = Column(String(255), nullable=True)
    hausa_name = Column(String(255), nullable=True)
    category = Column(SAEnum(IngredientCategory), nullable=False)
    is_base_ingredient = Column(Boolean, default=True)
    embedding = Column(Vector(384), nullable=True)  # all-MiniLM-L6-v2

    # Relationships
    dish_ingredients = relationship("DishIngredient", back_populates="ingredient")

    def __repr__(self):
        return f"<Ingredient {self.canonical_name}>"


class DishIngredient(Base):
    """Many-to-many: which ingredients a dish uses, with quantities and substitutes."""

    __tablename__ = "dish_ingredients"
    __table_args__ = (
        UniqueConstraint("dish_id", "ingredient_id", name="uq_dish_ingredient"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dish_id = Column(UUID(as_uuid=True), ForeignKey("dishes.id", ondelete="CASCADE"), nullable=False)
    ingredient_id = Column(UUID(as_uuid=True), ForeignKey("ingredients.id", ondelete="CASCADE"), nullable=False)
    quantity_grams = Column(Float, nullable=True)
    is_required = Column(Boolean, default=True)
    substitute_ids = Column(ARRAY(UUID(as_uuid=True)), nullable=True, default=list)
    substitution_notes = Column(Text, nullable=True)

    # Relationships
    dish = relationship("Dish", back_populates="dish_ingredients")
    ingredient = relationship("Ingredient", back_populates="dish_ingredients")

    def __repr__(self):
        return f"<DishIngredient dish={self.dish_id} ingredient={self.ingredient_id}>"
