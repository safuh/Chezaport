# Identity observation and synthetic traffic testing

ChezaPort includes optional, structured request telemetry for controlled diagnostics. It is disabled by default.

## What is recorded

When `IDENTITY_OBSERVATION_ENABLED=true`, the application emits an `identity_observation` event with:

- Application request ID (also returned as `X-Request-ID` and included through structured-log context).
- Synthetic test run and profile labels (`X-Test-Run-ID`, `X-Test-Profile`).
- User-Agent, Accept-Language, selected `Sec-CH-UA*` client hints, and `Sec-Fetch-Site`.
- Cloudflare Ray ID, HTTP method, path, and response status.
- `CF-Connecting-IP` only if `TRUST_CLOUDFLARE_PROXY_HEADERS=true` and the value parses as a valid IP address.

Cookies, authorization headers, credentials, request bodies, and raw `X-Forwarded-For` are not recorded by this middleware. Client hints and user-agent strings are diagnostic signals, not proof of a unique person or device.

## Safe enablement

1. Confirm that requests to the Render origin are only accepted through the trusted Cloudflare edge. A Cloudflare response header alone does not prove that an origin cannot be reached by another route.
2. Enable `IDENTITY_OBSERVATION_ENABLED=true` for a limited test window.
3. Enable `TRUST_CLOUDFLARE_PROXY_HEADERS=true` only after step 1 is verified. Otherwise leave it false; the test-run and browser metadata still correlate without a claimed visitor IP.
4. Restrict log access, set an operational retention period, and ensure the privacy notice reflects any production use.
5. Disable enhanced observation after the test window if it is no longer needed.

## Running the local simulator

From the Kali simulator checkout:

```bash
cd /home/harry/AceCode/chezaportsimulator
./multi_identity_camoufox.sh --concurrency 3 --pages-per-profile 3
```

The harness is limited to three concurrent synthetic browser profiles and public read-only pages. It does not submit forms, sign in, alter betting data, spoof public IPs, or bypass Cloudflare controls. All profiles share the Kali machine's ordinary network egress. A different user-agent, viewport, timezone, or MAC address does not create another public IP.

Use the report's `test_run_id` and profile label to find corresponding `identity_observation` events in Render logs. Compare the configured profile with the observed browser headers and the server-side client IP only when the trusted-proxy setting is active. Cloudflare Ray IDs identify edge requests, not visitors.
