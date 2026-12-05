"""Public advertising and GEO-aware affiliate monetization endpoints.

Affiliate destinations are operator-configured per country and placement. The
application only redirects to an operator-configured, exact allowlisted partner host;
it never accepts an arbitrary destination from a visitor.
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
    "megapari_homepage",
    "megapari_match_predictions",
    "megapari_fixture_analysis",
    "megapari_competition_page",
    "megapari_mobile_banner",
}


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
    allowed_hosts = {
        host.strip().lower().rstrip(".")
        for host in settings.affiliate_allowed_hosts
        if host.strip()
    }
    eligible: dict[str, str] = {}
    for placement, destination in country_links.items():
        if placement not in AFFILIATE_PLACEMENTS:
            continue
        parsed = urlparse(destination)
        if (
            parsed.scheme == "https"
            and parsed.hostname is not None
            and parsed.hostname.lower().rstrip(".") in allowed_hosts
            and parsed.port in (None, 443)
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
    adsterra_ready = bool(
        settings.ads_provider == "adsterra"
        and settings.adsterra_publisher_snippets_verified
        and settings.adsterra_native_banner_key
    )
    enabled = bool(
        settings.ads_enabled
        and ((adsense_ready and settings.ads_consent_platform_ready) or adsterra_ready)
    )
    if settings.ads_provider == "adsterra":
        # One publisher-supplied native container unit only. Popunder,
        # direct-link, unknown /14 and legacy /22 formats are excluded.
        slots = (
            {"in_feed": {"kind": "container", "key": settings.adsterra_native_banner_key}}
            if adsterra_ready
            else {}
        )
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
async def get_affiliate_configuration(request: Request, response: Response) -> dict[str, object]:
    """Expose only placements eligible for the request's edge-resolved country."""
    response.headers["Cache-Control"] = "private, no-store"
    settings = request.app.state.settings
    country, links = _eligible_links(request)
    api_prefix = settings.api_prefix.rstrip("/")
    return {
        "enabled": bool(links),
        "country": country,
        **({"partner_name": settings.affiliate_program_name} if links else {}),
        "placements": {
            placement: f"{api_prefix}/v1/monetization/affiliate/{placement}" for placement in links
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
    logger.info("affiliate_click country=%s placement=%s", country, placement)
    return RedirectResponse(
        destination, status_code=302, headers={"Cache-Control": "private, no-store"}
    )
