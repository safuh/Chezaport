"""Administrator-only management for regulated partner campaigns.

Campaign records remain private to administrators. Public delivery is deliberately
separate and must not be enabled until age verification and approved-creative
delivery controls are integrated.
"""

from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime
from typing import Annotated
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import PartnerCampaign

router = APIRouter(prefix="/admin/partner-campaigns", tags=["partner campaigns"])
_bearer = HTTPBearer(auto_error=False)


async def _session(request: Request) -> AsyncIterator[AsyncSession]:
    factory = request.app.state.db_session_factory
    async with factory() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(_session)]


async def _require_admin(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(_bearer)],
) -> None:
    validator: Callable[[str], Awaitable[bool]] | None = getattr(
        request.app.state, "admin_token_validator", None
    )
    if validator is None:
        raise HTTPException(
            status_code=503, detail="Administrator authentication is not configured"
        )
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Bearer access token required")
    if not await validator(credentials.credentials):
        raise HTTPException(status_code=403, detail="Administrator access required")


class CampaignCreate(BaseModel):
    campaign_name: str = Field(min_length=3, max_length=160)
    operator_name: str = Field(min_length=2, max_length=160)
    operator_license_number: str = Field(min_length=2, max_length=100)
    creative_text: str = Field(min_length=5, max_length=5000)
    disclosure_text: str = Field(min_length=5, max_length=500)
    destination_url: str = Field(min_length=8, max_length=2048)

    @field_validator("destination_url")
    @classmethod
    def require_https_destination(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Partner destination must be a valid HTTPS URL")
        return value


class CampaignApproval(BaseModel):
    gra_approval_reference: str = Field(min_length=2, max_length=160)
    kfcb_classification_reference: str = Field(min_length=2, max_length=160)
    valid_from: datetime
    valid_until: datetime

    @model_validator(mode="after")
    def validate_window(self) -> "CampaignApproval":
        start = self.valid_from
        end = self.valid_until
        if start.tzinfo is None or end.tzinfo is None:
            raise ValueError("Campaign approval dates must include a timezone")
        if end <= start:
            raise ValueError("Campaign expiry must be after its start")
        if end <= datetime.now(UTC):
            raise ValueError("Cannot approve an already expired campaign")
        return self


class CampaignStatusUpdate(BaseModel):
    status: str = Field(pattern="^(paused|expired)$")


class CampaignRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campaign_name: str
    operator_name: str
    operator_license_number: str
    gra_approval_reference: str | None
    kfcb_classification_reference: str | None
    creative_text: str
    disclosure_text: str
    destination_url: str
    status: str
    valid_from: datetime | None
    valid_until: datetime | None
    created_at: datetime
    updated_at: datetime


@router.get("", response_model=list[CampaignRead], dependencies=[Depends(_require_admin)])
async def list_partner_campaigns(session: SessionDep) -> list[CampaignRead]:
    rows = await session.scalars(
        select(PartnerCampaign).order_by(PartnerCampaign.created_at.desc())
    )
    return [CampaignRead.model_validate(row) for row in rows.all()]


@router.post(
    "", response_model=CampaignRead, status_code=201, dependencies=[Depends(_require_admin)]
)
async def create_partner_campaign(body: CampaignCreate, session: SessionDep) -> CampaignRead:
    campaign = PartnerCampaign(**body.model_dump(), status="draft")
    session.add(campaign)
    await session.commit()
    await session.refresh(campaign)
    return CampaignRead.model_validate(campaign)


@router.post(
    "/{campaign_id}/approve",
    response_model=CampaignRead,
    dependencies=[Depends(_require_admin)],
)
async def approve_partner_campaign(
    campaign_id: str, body: CampaignApproval, session: SessionDep
) -> CampaignRead:
    campaign = await session.scalar(
        select(PartnerCampaign).where(PartnerCampaign.id == campaign_id).with_for_update()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Partner campaign not found")
    campaign.gra_approval_reference = body.gra_approval_reference
    campaign.kfcb_classification_reference = body.kfcb_classification_reference
    campaign.valid_from = body.valid_from
    campaign.valid_until = body.valid_until
    campaign.status = "approved"
    await session.commit()
    await session.refresh(campaign)
    return CampaignRead.model_validate(campaign)


@router.patch(
    "/{campaign_id}/status",
    response_model=CampaignRead,
    dependencies=[Depends(_require_admin)],
)
async def update_partner_campaign_status(
    campaign_id: str, body: CampaignStatusUpdate, session: SessionDep
) -> CampaignRead:
    campaign = await session.scalar(
        select(PartnerCampaign).where(PartnerCampaign.id == campaign_id).with_for_update()
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Partner campaign not found")
    campaign.status = body.status
    await session.commit()
    await session.refresh(campaign)
    return CampaignRead.model_validate(campaign)
