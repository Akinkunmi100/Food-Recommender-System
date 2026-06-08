"""Nigerian-International food equivalence mapping model."""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, DateTime, Enum as SAEnum, ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.enums import EquivalenceConfidence


class EquivalenceMap(Base):
    """Maps Nigerian dishes to internationally recognized equivalents."""

    __tablename__ = "equivalence_map"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nigerian_dish_id = Column(
        UUID(as_uuid=True),
        ForeignKey("dishes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    international_dish_name = Column(String(255), nullable=False)
    international_cuisine = Column(String(100), nullable=False)  # "Spanish", "Turkish", etc.
    similarity_basis = Column(Text, nullable=False)  # "Both are one-pot spiced rice dishes"
    nutritional_comparison = Column(JSONB, nullable=True)  # Side-by-side macros
    confidence = Column(
        SAEnum(EquivalenceConfidence),
        default=EquivalenceConfidence.MODERATE,
    )
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    nigerian_dish = relationship("Dish", back_populates="equivalences")

    def __repr__(self):
        return f"<EquivalenceMap {self.nigerian_dish_id} ↔ {self.international_dish_name}>"
