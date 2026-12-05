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


def test_identity_observation_is_opt_in_and_does_not_trust_spoofed_ip(monkeypatch) -> None:
    from chezaport.core import middleware

    events = []

    class CaptureLog:
        def info(self, event, **fields):
            events.append((event, fields))

    monkeypatch.setattr(middleware, "log", CaptureLog())
    settings = make_settings().model_copy(update={"identity_observation_enabled": True})
    with TestClient(create_app(settings)) as client:
        response = client.get(
            "/api/health",
            headers={
                "CF-Connecting-IP": "203.0.113.77",
                "X-Forwarded-For": "198.51.100.42",
                "X-Test-Run-ID": "test-run-123",
                "X-Test-Profile": "desktop",
                "User-Agent": "synthetic-agent",
                "Accept-Language": "en-KE,en;q=0.9",
                "Sec-CH-UA": '"Chromium";v="131"',
                "Sec-CH-UA-Mobile": "?0",
                "Sec-CH-UA-Platform": '"Linux"',
                "Sec-Fetch-Site": "same-origin",
            },
        )

    assert response.status_code == 200
    event, fields = events[-1]
    assert event == "identity_observation"
    assert fields["client_ip"] is None
    assert fields["client_ip_trusted"] is False
    assert fields["test_run_id"] == "test-run-123"
    assert fields["test_profile"] == "desktop"
    assert fields["user_agent"] == "synthetic-agent"
    assert fields["accept_language"] == "en-KE,en;q=0.9"
    assert fields["sec_ch_ua_mobile"] == "?0"
    assert fields["sec_ch_ua_platform"] == '"Linux"'


def test_identity_observation_trusts_cloudflare_ip_when_explicitly_enabled(monkeypatch) -> None:
    from chezaport.core import middleware

    events = []

    class CaptureLog:
        def info(self, event, **fields):
            events.append((event, fields))

    monkeypatch.setattr(middleware, "log", CaptureLog())
    settings = make_settings().model_copy(
        update={
            "identity_observation_enabled": True,
            "trust_cloudflare_proxy_headers": True,
        }
    )
    with TestClient(create_app(settings)) as client:
        response = client.get(
            "/api/health",
            headers={"CF-Connecting-IP": "203.0.113.77"},
        )

    assert response.status_code == 200
    event, fields = events[-1]
    assert event == "identity_observation"
    assert fields["client_ip"] == "203.0.113.77"
    assert fields["client_ip_trusted"] is True


def test_identity_observation_ignores_invalid_cloudflare_ip(monkeypatch) -> None:
    from chezaport.core import middleware

    events = []

    class CaptureLog:
        def info(self, event, **fields):
            events.append((event, fields))

    monkeypatch.setattr(middleware, "log", CaptureLog())
    settings = make_settings().model_copy(
        update={
            "identity_observation_enabled": True,
            "trust_cloudflare_proxy_headers": True,
        }
    )
    with TestClient(create_app(settings)) as client:
        response = client.get(
            "/api/health",
            headers={"CF-Connecting-IP": "not-an-ip"},
        )

    assert response.status_code == 200
    assert events[-1][1]["client_ip"] is None
    assert events[-1][1]["client_ip_trusted"] is False


def test_favicon_request_does_not_return_not_found() -> None:
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/favicon.ico")

    assert response.status_code == 204
    assert response.content == b""


def test_validation_errors_do_not_echo_submitted_values() -> None:
    secret_value = "do-not-reflect-this-value"
    with TestClient(create_app(make_settings())) as client:
        response = client.get("/api/v1/fixtures", params={"limit": secret_value})

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["message"] == "Please check the submitted information"
    assert secret_value not in response.text
    assert all("input" not in item for item in body["error"]["details"])
