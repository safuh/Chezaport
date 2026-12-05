from fastapi.testclient import TestClient

from chezaport.app import create_app
from chezaport.core.config import Settings

GEO_HEADERS_KE = {"CF-IPCountry": "KE", "CF-Ray": "test-ray", "CF-Connecting-IP": "203.0.113.10"}
GEO_HEADERS_UG = {"CF-IPCountry": "UG", "CF-Ray": "test-ray", "CF-Connecting-IP": "203.0.113.11"}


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
        "consent_required": False,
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
        adsterra_publisher_snippets_verified=True,
        adsterra_native_banner_key="a4ca86484ccd7abdf62892b27e818505",
        ads_consent_platform_ready=True,
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/monetization/ads")

    body = response.json()
    assert body["enabled"] is True
    assert body["provider"] == "adsterra"
    assert body["publisher_id"] is None
    assert body["slots"] == {
        "in_feed": {"kind": "container", "key": "a4ca86484ccd7abdf62892b27e818505"}
    }
    assert body["automatic_ads"] is True
    assert body["consent_required"] is False


def test_adsterra_stays_disabled_until_publisher_snippets_are_verified() -> None:
    settings = make_settings(
        ads_enabled=True,
        ads_provider="adsterra",
        adsterra_publisher_snippets_verified=False,
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/monetization/ads")

    body = response.json()
    assert body["enabled"] is False
    assert body["provider"] == "none"
    assert body["slots"] == {}
    assert body["automatic_ads"] is False


def test_adsterra_requires_a_publisher_native_unit_key() -> None:
    settings = make_settings(
        ads_enabled=True,
        ads_provider="adsterra",
        adsterra_publisher_snippets_verified=True,
        adsterra_native_banner_key=None,
    )
    with TestClient(create_app(settings)) as client:
        body = client.get("/api/v1/monetization/ads").json()

    assert body["enabled"] is False
    assert body["slots"] == {}


def test_adsterra_is_not_blocked_by_the_adsense_cmp_flag() -> None:
    settings = make_settings(
        ads_enabled=True,
        ads_provider="adsterra",
        adsterra_publisher_snippets_verified=True,
        adsterra_native_banner_key="a4ca86484ccd7abdf62892b27e818505",
        ads_consent_platform_ready=False,
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/monetization/ads")

    assert response.json()["enabled"] is True
    assert response.json()["consent_required"] is False
    assert response.json()["automatic_ads"] is True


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


def test_dashboard_keeps_only_the_single_native_ad_unit_loader() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert 'id="adConsent"' not in response.text
    assert 'data-ad-placement="top_banner"' in response.text
    assert 'data-ad-placement="in_feed"' in response.text
    assert 'data-ad-placement="sidebar"' in response.text
    assert 'data-ad-placement="sidebar_tower"' not in response.text
    assert 'data-ad-placement="bottom_banner"' in response.text
    assert "localStorage" not in response.text
    assert "renderAdSlots();" in response.text
    assert "https://bauval.org/21/" in response.text
    assert "https://bauval.org/22/" not in response.text
    assert "627338649fffaae68b07e76f96c74822" not in response.text
    assert "55db532dba29fff7f2881865cea244e8" not in response.text
    assert "90c72744674b1e05ba38c56eb48a71b1" not in response.text
    assert "abscloud.org" not in response.text
    assert "araplhn.org" not in response.text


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


def test_affiliate_links_are_only_exposed_for_edge_resolved_eligible_geo() -> None:
    settings = make_settings(
        affiliate_enabled=True,
        affiliate_allowed_hosts=["affiliate.example"],
        affiliate_campaigns={
            "KE": {
                "homepage_header": "https://affiliate.example/L?tag=kenya_header",
                "match_predictions": "https://affiliate.example/L?tag=kenya_predictions",
                "unknown_slot": "https://affiliate.example/L?tag=ignored",
                "bad_host": "https://example.com/not-our-partner",
            },
            "UG": {"homepage_header": "https://affiliate.example/L?tag=uganda"},
        },
    )
    with TestClient(create_app(settings)) as client:
        unknown_geo = client.get("/api/v1/monetization/affiliates")
        forged_geo = client.get("/api/v1/monetization/affiliates", headers={"CF-IPCountry": "KE"})
        kenya = client.get("/api/v1/monetization/affiliates", headers=GEO_HEADERS_KE)
        uganda = client.get("/api/v1/monetization/affiliates", headers=GEO_HEADERS_UG)

    assert unknown_geo.json() == {"enabled": False, "country": None, "placements": {}}
    assert forged_geo.json() == {"enabled": False, "country": None, "placements": {}}
    assert kenya.json() == {
        "enabled": True,
        "country": "KE",
        "partner_name": "Jumia Affiliate Partner",
        "placements": {
            "homepage_header": "/api/v1/monetization/affiliate/homepage_header",
            "match_predictions": "/api/v1/monetization/affiliate/match_predictions",
        },
    }
    assert uganda.json()["placements"] == {
        "homepage_header": "/api/v1/monetization/affiliate/homepage_header"
    }


def test_affiliate_redirect_uses_only_configured_campaign_destination() -> None:
    settings = make_settings(
        affiliate_enabled=True,
        affiliate_allowed_hosts=["affiliate.example"],
        affiliate_campaigns={
            "KE": {
                "homepage_header": "https://affiliate.example/L?tag=kenya_header",
            }
        },
    )
    with TestClient(create_app(settings)) as client:
        blocked = client.get(
            "/api/v1/monetization/affiliate/homepage_header", follow_redirects=False
        )
        redirected = client.get(
            "/api/v1/monetization/affiliate/homepage_header",
            headers=GEO_HEADERS_KE,
            follow_redirects=False,
        )
        unknown_placement = client.get(
            "/api/v1/monetization/affiliate/arbitrary",
            headers=GEO_HEADERS_KE,
        )

    assert blocked.status_code == 404
    assert redirected.status_code == 302
    assert redirected.headers["location"] == "https://affiliate.example/L?tag=kenya_header"
    assert unknown_placement.status_code == 404


def test_affiliate_campaign_is_rejected_without_partner_host_allowlist() -> None:
    settings = make_settings(
        affiliate_enabled=True,
        affiliate_campaigns={"KE": {"homepage_header": "https://affiliate.example/L?tag=kenya"}},
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/monetization/affiliates", headers=GEO_HEADERS_KE)

    assert response.json() == {"enabled": False, "country": "KE", "placements": {}}


def test_affiliate_campaigns_are_disabled_by_default() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/v1/monetization/affiliates", headers=GEO_HEADERS_KE)

    assert response.json() == {"enabled": False, "country": None, "placements": {}}


def test_dashboard_exposes_both_partner_placement_groups_without_ops_panel() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert 'data-affiliate-placement="match_predictions"' in response.text
    assert 'data-affiliate-placement="megapari_match_predictions"' in response.text
    assert 'data-affiliate-placement="megapari_homepage"' in response.text
    assert 'id="dataQuality"' not in response.text
    assert "Automated database integrity checks" not in response.text
