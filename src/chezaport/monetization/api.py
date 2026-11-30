"""Public advertising and GEO-aware affiliate monetization endpoints.

Affiliate destinations are operator-configured per country and placement. The
application only redirects to the approved 1xPartners tracking host; it never
accepts an arbitrary destination from a visitor.
"""

import logging
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import RedirectResponse

router = APIRouter(tags=["Monetization"])
logger = logging.getLogger(__name__)

AFFILIATE_PLACEMENTS = {
    "homepage_header",
    "match_predictions",
    "fixture_analysis",
    "competition_page",
    "mobile_banner",
}
AFFILIATE_HOSTS = {"szxfyykhub2g.com"}


def _country_code(request: Request) -> str | None:
    """Read country from the Cloudflare edge, which overwrites visitor-supplied GEO."""
    # The Render service is served behind Cloudflare. Require Cloudflare's edge
    # request markers as well as its country header; never trust query parameters
    # or generic X-Forwarded-* values for campaign eligibility.
    if not request.headers.get("cf-ray") or not request.headers.get("cf-connecting-ip"):
        return None
    for header in ("cf-ipcountry",):
        value = request.headers.get(header, "").strip().upper()
        if len(value) == 2 and value.isalpha() and value != "XX":
            return value
    return None


def _eligible_links(request: Request) -> tuple[str | None, dict[str, str]]:
    settings = request.app.state.settings
    if not settings.affiliate_enabled:
        return None, {}
    country = _country_code(request)
    if country is None:
        return None, {}
    campaigns = settings.affiliate_campaigns
    country_links = campaigns.get(country, {})
    eligible: dict[str, str] = {}
    for placement, destination in country_links.items():
        if placement not in AFFILIATE_PLACEMENTS:
            continue
        parsed = urlparse(destination)
        if (
            parsed.scheme == "https"
            and parsed.hostname in AFFILIATE_HOSTS
            and not parsed.username
            and not parsed.password
        ):
            eligible[placement] = destination
    return country, eligible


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


@router.get("/monetization/affiliates", summary="Eligible affiliate placements")
async def get_affiliate_configuration(
    request: Request, response: Response
) -> dict[str, object]:
    """Expose only placements eligible for the request's edge-resolved country."""
    response.headers["Cache-Control"] = "private, no-store"
    country, links = _eligible_links(request)
    api_prefix = request.app.state.settings.api_prefix.rstrip("/")
    return {
        "enabled": bool(links),
        "country": country,
        "placements": {
            placement: f"{api_prefix}/v1/monetization/affiliate/{placement}"
            for placement in links
        },
    }


@router.get("/monetization/affiliate/{placement}", include_in_schema=False)
async def redirect_affiliate(request: Request, placement: str) -> RedirectResponse:
    """Record a click and redirect only when the visitor GEO is campaign-eligible."""
    if placement not in AFFILIATE_PLACEMENTS:
        raise HTTPException(status_code=404, detail="Affiliate placement not found")
    country, links = _eligible_links(request)
    destination = links.get(placement)
    if destination is None:
        raise HTTPException(status_code=404, detail="No affiliate campaign is eligible here")
    logger.info(
        "affiliate_click",
        extra={"affiliate_country": country, "affiliate_placement": placement},
    )
    return RedirectResponse(
        destination, status_code=302, headers={"Cache-Control": "private, no-store"}
    )
