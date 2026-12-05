"""Serve the bundled first-party sports dashboard."""

from importlib.resources import files

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response

router = APIRouter(include_in_schema=False)


@router.get("/", response_class=HTMLResponse, name="sports_dashboard")
async def sports_dashboard() -> HTMLResponse:
    """Serve the same-origin dashboard; data remains sourced from the API."""
    page = files("chezaport.web").joinpath("index.html").read_text(encoding="utf-8")
    return HTMLResponse(page)


@router.get("/favicon.ico", include_in_schema=False)
async def favicon() -> Response:
    """Return an empty favicon response instead of a browser-generated 404."""
    return Response(status_code=204)


@router.get("/ads.txt", response_class=PlainTextResponse, include_in_schema=False)
async def ads_txt(request: Request) -> PlainTextResponse:
    """Publish the standard AdSense seller declaration at the required root path."""
    settings = request.app.state.settings
    if settings.ads_provider != "adsense" or not settings.adsense_publisher_id:
        return PlainTextResponse("", status_code=404)
    publisher = settings.adsense_publisher_id.removeprefix("ca-pub-")
    return PlainTextResponse(
        f"google.com, pub-{publisher}, DIRECT, f08c47fec0942fa0" + chr(10),
        media_type="text/plain",
    )


@router.get("/privacy", response_class=HTMLResponse, include_in_schema=False)
async def privacy_information() -> HTMLResponse:
    """Serve the first-party privacy and advertising disclosure."""
    page = files("chezaport.web").joinpath("privacy.html").read_text(encoding="utf-8")
    return HTMLResponse(page)
