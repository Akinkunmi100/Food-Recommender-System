"""add roles and subscription state

Revision ID: 4f2b98d5a1c0
Revises: 08cd11c2f713
Create Date: 2026-06-08
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "4f2b98d5a1c0"
down_revision: Union[str, None] = "08cd11c2f713"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "users",
        sa.Column("subscription_plan", sa.String(length=20), nullable=False, server_default="free"),
    )
    op.add_column("users", sa.Column("subscription_provider", sa.String(length=20), nullable=True))
    op.add_column("users", sa.Column("subscription_reference", sa.String(length=255), nullable=True))
    op.add_column(
        "users",
        sa.Column("subscription_status", sa.String(length=30), nullable=False, server_default="inactive"),
    )
    op.add_column("users", sa.Column("subscription_expires_at", sa.DateTime(), nullable=True))
    op.add_column("users", sa.Column("adventure_mode_until", sa.DateTime(), nullable=True))
    op.create_index(
        op.f("ix_users_subscription_reference"),
        "users",
        ["subscription_reference"],
        unique=False,
    )
    op.create_table(
        "community_recipe_submissions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("submitter_id", sa.UUID(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("recipe", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("review_notes", sa.Text(), nullable=True),
        sa.Column("reviewer_id", sa.UUID(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["submitter_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_community_recipe_submissions_status"),
        "community_recipe_submissions",
        ["status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_community_recipe_submissions_submitter_id"),
        "community_recipe_submissions",
        ["submitter_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_community_recipe_submissions_submitter_id"),
        table_name="community_recipe_submissions",
    )
    op.drop_index(
        op.f("ix_community_recipe_submissions_status"),
        table_name="community_recipe_submissions",
    )
    op.drop_table("community_recipe_submissions")
    op.drop_index(op.f("ix_users_subscription_reference"), table_name="users")
    op.drop_column("users", "subscription_expires_at")
    op.drop_column("users", "adventure_mode_until")
    op.drop_column("users", "subscription_status")
    op.drop_column("users", "subscription_reference")
    op.drop_column("users", "subscription_provider")
    op.drop_column("users", "subscription_plan")
    op.drop_column("users", "is_admin")
