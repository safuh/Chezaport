from fastapi.testclient import TestClient

from chezaport.app import create_app
from chezaport.core.config import Settings


def make_settings() -> Settings:
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        cors_origins=["https://example.com"],
        _env_file=None,
    )


def test_health_endpoint() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_security_headers_are_applied_to_public_responses() -> None:
    with TestClient(create_app(make_settings())) as client:
        api_response = client.get("/api/health")
        dashboard_response = client.get("/")

    assert api_response.headers["X-Content-Type-Options"] == "nosniff"
    assert api_response.headers["X-Frame-Options"] == "DENY"
    assert api_response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert api_response.headers["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"
    assert api_response.headers["Cross-Origin-Opener-Policy"] == "same-origin"
    assert api_response.headers["Cross-Origin-Resource-Policy"] == "same-origin"
    csp = dashboard_response.headers["Content-Security-Policy"]
    assert "frame-ancestors 'none'" in csp
    assert "script-src 'self' 'unsafe-inline' https://bauval.org" in csp
    assert "style-src 'self' 'unsafe-inline'" in csp
    assert "frame-src 'self' https://bauval.org" in csp
    assert "static.nresystems.com" not in csp
    assert "cdn.cloudvideosa.com" not in csp
    assert "cdn.storageimagedisplay.com" not in csp


def test_request_id_is_generated_and_returned() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.headers.get("X-Request-ID")


def test_valid_request_id_is_propagated() -> None:
    request_id = "2f3b5b74-6a89-4e8e-a1b0-8e4ef1c4f9b1"
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/health", headers={"X-Request-ID": request_id})

    assert response.headers["X-Request-ID"] == request_id


def test_invalid_request_id_is_replaced() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/health", headers={"X-Request-ID": "not-a-uuid"})

    assert response.headers["X-Request-ID"] != "not-a-uuid"


def test_not_found_uses_error_envelope() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/does-not-exist")

    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "not_found"
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_cors_policy_is_explicit() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.options(
            "/api/health",
            headers={
                "Origin": "https://example.com",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://example.com"


def test_versioned_api_discovery_endpoint() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/v1/")

    assert response.status_code == 200
    assert response.json() == {"name": "Chezaport API", "version": "v1"}


def test_admin_api_fails_closed_when_authorization_is_not_configured() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/v1/admin/users")

    assert response.status_code == 503


def test_admin_api_requires_bearer_access_token() -> None:
    async def allow_admin(_: str) -> bool:
        return True

    with TestClient(create_app(make_settings(), admin_token_validator=allow_admin)) as client:
        response = client.get("/api/v1/admin/users")

    assert response.status_code == 401


def test_admin_api_rejects_non_admin_token() -> None:
    async def deny_admin(_: str) -> bool:
        return False

    with TestClient(create_app(make_settings(), admin_token_validator=deny_admin)) as client:
        response = client.get(
            "/api/v1/admin/users", headers={"Authorization": "Bearer viewer-token"}
        )

    assert response.status_code == 403


def test_dashboard_is_served_from_application_root() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "Chezaport" in response.text
    assert "League table" in response.text
    assert "fixtures" in response.text


def test_dashboard_is_same_origin_and_contains_no_external_runtime_dependencies() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert "fetch(API+path" in response.text
    assert "https://cdn" not in response.text
    assert "betting" not in response.text.lower()
