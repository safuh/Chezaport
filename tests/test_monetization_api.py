from fastapi.testclient import TestClient

from chezaport.app import create_app
from chezaport.core.config import Settings


def make_settings(**overrides: object) -> Settings:
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        _env_file=None,
        **overrides,
    )


def test_ads_are_disabled_by_default() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/v1/monetization/ads")

    assert response.status_code == 200
    assert response.json() == {
        "enabled": False,
        "provider": "none",
        "publisher_id": None,
        "slots": {},
        "consent_required": True,
        "consent_platform_ready": False,
        "automatic_ads": False,
    }


def test_ads_require_explicit_provider_enablement_and_publisher() -> None:
    settings = make_settings(
        ads_enabled=True,
        ads_provider="adsense",
        adsense_publisher_id="ca-pub-1234567890123456",
        ads_consent_platform_ready=True,
        adsense_slot_top_banner="1234567890",
        adsense_slot_sidebar="1234567891",
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/monetization/ads")

    assert response.status_code == 200
    body = response.json()
    assert body["enabled"] is True
    assert body["provider"] == "adsense"
    assert body["publisher_id"] == "ca-pub-1234567890123456"
    assert body["slots"] == {"top_banner": "1234567890", "sidebar": "1234567891"}
    assert body["automatic_ads"] is False


def test_adsterra_exposes_only_the_in_page_banner_after_explicit_enablement() -> None:
    settings = make_settings(
        ads_enabled=True,
        ads_provider="adsterra",
        ads_consent_platform_ready=True,
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/monetization/ads")

    body = response.json()
    assert body["enabled"] is True
    assert body["provider"] == "adsterra"
    assert body["publisher_id"] is None
    assert body["slots"] == {"in_feed": "container-5323d5e22c07dfb7cfda0e005164551e"}
    assert body["automatic_ads"] is False


def test_adsterra_is_gated_by_user_consent_not_the_adsense_cmp_flag() -> None:
    settings = make_settings(
        ads_enabled=True,
        ads_provider="adsterra",
        ads_consent_platform_ready=False,
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/monetization/ads")

    assert response.json()["enabled"] is True
    assert response.json()["consent_required"] is True


def test_ads_txt_is_not_published_without_a_publisher_id() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/ads.txt")

    assert response.status_code == 404


def test_ads_txt_is_available_before_ad_delivery_is_enabled() -> None:
    settings = make_settings(
        ads_enabled=False,
        ads_provider="adsense",
        adsense_publisher_id="ca-pub-1234567890123456",
        ads_consent_platform_ready=False,
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/ads.txt")

    assert response.status_code == 200
    assert response.text == "google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n"


def test_ads_txt_uses_configured_publisher_id() -> None:
    settings = make_settings(
        ads_enabled=True,
        ads_provider="adsense",
        adsense_publisher_id="ca-pub-1234567890123456",
        ads_consent_platform_ready=True,
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/ads.txt")

    assert response.status_code == 200
    assert response.text == "google.com, pub-1234567890123456, DIRECT, f08c47fec0942fa0\n"


def test_dashboard_has_opt_in_advertising_and_non_intrusive_slots() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert 'id="adConsent"' in response.text
    assert 'data-ad-placement="top_banner"' in response.text
    assert 'data-ad-placement="in_feed"' in response.text
    assert 'data-ad-placement="sidebar"' in response.text
    assert 'data-ad-placement="bottom_banner"' in response.text
    assert "localStorage.getItem(AD_CONSENT_KEY)!=='granted'" in response.text


def test_ads_txt_is_published_at_the_site_root_and_privacy_page_is_available() -> None:
    with TestClient(create_app(make_settings())) as client:
        ads_txt = client.get("/ads.txt")
        privacy = client.get("/privacy")

    assert ads_txt.status_code == 404
    assert privacy.status_code == 200
    assert "Privacy and advertising" in privacy.text


def test_invalid_adsense_publisher_id_is_rejected() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        make_settings(
            ads_enabled=True,
            ads_provider="adsense",
            adsense_publisher_id="ca-pub-not-a-valid-id",
        )
