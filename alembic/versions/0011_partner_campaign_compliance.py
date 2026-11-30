"""Add compliance-controlled partner campaigns.

Revision ID: 0011_partner_campaign_compliance
Revises: 0010_player_analytics_indexes
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011_partner_campaign_compliance"
down_revision: str | None = "0010_player_analytics_indexes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "partner_campaigns",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("campaign_name", sa.String(length=160), nullable=False),
        sa.Column("operator_name", sa.String(length=160), nullable=False),
        sa.Column("operator_license_number", sa.String(length=100), nullable=False),
        sa.Column("gra_approval_reference", sa.String(length=160), nullable=True),
        sa.Column("kfcb_classification_reference", sa.String(length=160), nullable=True),
        sa.Column("creative_text", sa.Text(), nullable=False),
        sa.Column("disclosure_text", sa.String(length=500), nullable=False),
        sa.Column("destination_url", sa.String(length=2048), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="draft", nullable=False),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=True),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'approved', 'paused', 'expired')",
            name="ck_partner_campaigns_status",
        ),
    )


def downgrade() -> None:
    op.drop_table("partner_campaigns")
