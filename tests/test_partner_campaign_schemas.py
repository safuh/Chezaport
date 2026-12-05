from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from chezaport.monetization.admin_api import CampaignApproval, CampaignCreate


def test_partner_campaign_requires_https_destination() -> None:
    with pytest.raises(ValidationError, match="HTTPS"):
        CampaignCreate(
            campaign_name="Example campaign",
            operator_name="Example operator",
            operator_license_number="GRA-EXAMPLE-01",
            creative_text="Approved creative wording",
            disclosure_text="Paid partnership disclosure",
            destination_url="http://example.test",
        )


def test_partner_campaign_approval_requires_timezone_aware_validity() -> None:
    with pytest.raises(ValidationError, match="timezone"):
        CampaignApproval(
            gra_approval_reference="GRA-APPROVAL-01",
            kfcb_classification_reference="KFCB-CLASS-01",
            valid_from=datetime.now(),
            valid_until=datetime.now() + timedelta(days=1),
        )

    with pytest.raises(ValidationError, match="already expired"):
        CampaignApproval(
            gra_approval_reference="GRA-APPROVAL-01",
            kfcb_classification_reference="KFCB-CLASS-01",
            valid_from=datetime.now(UTC) - timedelta(days=2),
            valid_until=datetime.now(UTC) - timedelta(days=1),
        )
