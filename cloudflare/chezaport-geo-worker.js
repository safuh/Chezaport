/**
 * Cloudflare Worker: GEO-aware proxy for ChezaPort affiliate campaigns.
 * Route the ChezaPort custom domain through this Worker.
 * Set CHEZAPORT_GEO_TOKEN to the same value as Render AFFILIATE_GEO_TOKEN.
 * Visitor-supplied GEO headers are overwritten at the edge.
 */
export default {
  async fetch(request, env) {
    const incoming = new URL(request.url);
    const upstream = new URL(
      incoming.pathname + incoming.search,
      "https://chezaport-web.onrender.com"
    );
    const forwarded = new Request(upstream, request);
    const headers = new Headers(forwarded.headers);
    const country = request.cf?.country;
    headers.set("CF-IPCountry", /^[A-Z]{2}$/.test(country || "") ? country : "XX");
    headers.set("X-Chezaport-Geo-Token", env.CHEZAPORT_GEO_TOKEN || "");
    headers.set("X-Forwarded-Host", incoming.host);
    return fetch(new Request(forwarded, { headers, redirect: "manual" }));
  },
};
