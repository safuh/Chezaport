"""Public, non-secret advertising configuration endpoints.

Ad delivery is opt-in and disabled by default. Only a validated publisher ID and
explicitly configured ad-unit IDs are exposed to the browser.
"""

from fastapi import APIRouter, Request

router = APIRouter(tags=["Monetization"])


@router.get("/monetization/ads", summary="Public advertising configuration")
async def get_ad_configuration(request: Request) -> dict[str, object]:
    """Return only the public configuration needed to render opted-in ad units."""
    settings = request.app.state.settings
    adsense_ready = bool(settings.ads_provider == "adsense" and settings.adsense_publisher_id)
    adsterra_ready = settings.ads_provider == "adsterra"
    enabled = bool(
        settings.ads_enabled
        and ((adsense_ready and settings.ads_consent_platform_ready) or adsterra_ready)
    )
    if settings.ads_provider == "adsterra":
        # One in-page unit only. Popunder/social-bar/direct-link codes are
        # intentionally excluded from the first-party dashboard integration.
        slots = {"in_feed": "container-5323d5e22c07dfb7cfda0e005164551e"}
    else:
        slots = {
            "top_banner": settings.adsense_slot_top_banner,
            "sidebar": settings.adsense_slot_sidebar,
            "in_feed": settings.adsense_slot_in_feed,
            "bottom_banner": settings.adsense_slot_bottom_banner,
        }
    return {
        "enabled": enabled,
        "provider": settings.ads_provider if enabled else "none",
        "publisher_id": settings.adsense_publisher_id if enabled and adsense_ready else None,
        "slots": {name: value for name, value in slots.items() if enabled and value},
        "consent_required": True,
        "consent_platform_ready": settings.ads_consent_platform_ready,
        "automatic_ads": False,
    }
