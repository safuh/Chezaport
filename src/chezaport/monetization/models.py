"""Persistence models for compliance-controlled partner campaigns."""

from datetime import datetime
from uuid import uuid4

from sqlalchemy import CheckConstraint, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from chezaport.core.database import Base


class PartnerCampaign(Base):
    """A partner placement with explicit regulatory approval evidence."""

    __tablename__ = "partner_campaigns"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'approved', 'paused', 'expired')",
            name="ck_partner_campaigns_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    campaign_name: Mapped[str] = mapped_column(String(160), nullable=False)
    operator_name: Mapped[str] = mapped_column(String(160), nullable=False)
    operator_license_number: Mapped[str] = mapped_column(String(100), nullable=False)
    gra_approval_reference: Mapped[str | None] = mapped_column(String(160))
    kfcb_classification_reference: Mapped[str | None] = mapped_column(String(160))
    creative_text: Mapped[str] = mapped_column(Text, nullable=False)
    disclosure_text: Mapped[str] = mapped_column(String(500), nullable=False)
    destination_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="draft", server_default="draft"
    )
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
