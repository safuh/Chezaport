"""Public, non-secret advertising configuration endpoints.

Ad delivery is controlled by the operator. Only configured publisher and ad-unit IDs
are exposed to the browser; Adsterra in-page placements load automatically.
"""

from fastapi import APIRouter, Request

router = APIRouter(tags=["Monetization"])


@router.get("/monetization/ads", summary="Public advertising configuration")
async def get_ad_configuration(request: Request) -> dict[str, object]:
    """Return only the public configuration needed to render configured ad units."""
    settings = request.app.state.settings
    adsense_ready = bool(settings.ads_provider == "adsense" and settings.adsense_publisher_id)
    adsterra_ready = settings.ads_provider == "adsterra"
    enabled = bool(
        settings.ads_enabled
        and ((adsense_ready and settings.ads_consent_platform_ready) or adsterra_ready)
    )
    if settings.ads_provider == "adsterra":
        # Fixed in-page placements only. Popunders, social bars, direct links,
        # and the tall skyscraper unit are intentionally excluded.
        slots = {
            "top_banner": {"key": "627338649fffaae68b07e76f96c74822", "width": 468, "height": 60},
            "in_feed": {"kind": "container", "key": "a4ca86484ccd7abdf62892b27e818505"},
            "sidebar": {"key": "89c8dcad6c478259fe0caf587a4d56eb", "width": 300, "height": 250},
            "sidebar_compact": {
                "key": "90c72744674b1e05ba38c56eb48a71b1", "width": 160, "height": 300
            },
            "sidebar_skyscraper": {
                "key": "55db532dba29fff7f2881865cea244e8", "width": 160, "height": 600
            },
            "bottom_banner": {
                "key": "a70b8e292e9c72c3c0659f53afc97753",
                "width": 728,
                "height": 90,
            },
            "mobile_banner": {
                "key": "147a4c6f039ff550dee455f0edcb6bfb",
                "width": 320,
                "height": 50,
            },
        }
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
        "consent_required": bool(enabled and settings.ads_provider != "adsterra"),
        "consent_platform_ready": settings.ads_consent_platform_ready,
        "automatic_ads": bool(enabled and settings.ads_provider == "adsterra"),
    }
