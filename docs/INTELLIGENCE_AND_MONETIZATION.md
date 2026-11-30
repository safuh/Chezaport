# Chezaport Intelligence, Advertising and Partner Operations

## Statistical match intelligence

The first match analyst is deterministic and non-generative. It uses a venue-adjusted,
recency-weighted Poisson goal model built from completed fixtures in the same competition
and season, strictly before the target kick-off.

It reports 1X2 probabilities, expected goals, goal totals, both-teams-to-score, likely
scorelines, sample coverage and team-selection intelligence. It prefers provider-linked
starters from up to five recent fixtures; when line-up history is unavailable, it falls back
to time-bounded registered squad members. Neither source is a confirmed XI. If neither data
source exists, selection is explicitly unavailable rather than guessed. Injuries, suspensions,
tactical changes, weather and travel are not modelled.

The minimum data gate is six completed competition matches and three matches for each team.
Sparse samples return an explicit insufficient-data state rather than invented probabilities.
The model has been evaluated on the live Premier League 2026/27 sample using the admin-only
endpoint `GET /api/v1/ops/prediction-backtest?competition_id=...&season_id=...`. It requires a
sync-operator bearer token and reports multiclass Brier score, log loss, over-2.5 and BTTS
Brier scores, total-goals MAE, most-likely-outcome accuracy, calibration bins and comparison
with an expanding historical-frequency baseline. The first 90 scored forecasts showed a small
improvement over that baseline for 1X2 (Brier 0.6545 vs 0.6652; log loss 1.0836 vs 1.0970;
most-likely outcome accuracy 42.2% vs 41.1%), but goal-market scores were worse (over 2.5
Brier 0.2718 vs 0.2533; BTTS Brier 0.2607 vs 0.2535). This is not sufficient to approve the
model for betting use. Keep goal probabilities experimental and improve calibration before
making performance claims. The evaluator excludes simultaneous kick-offs from one another's
histories and returns scored forecast records for audit. Fewer than 30 forecasts is labelled
limited-sample. Persist model version, training cutoff and feature provenance with future
forecasts. The interface is AI-analyst styled, but this is a statistical model, not a language
model.

## Monetization recommendation

Do not make AdSense the core revenue assumption. Begin with first-party direct sponsorship
inventory and clearly labelled non-gambling partners (sports equipment, fan experiences,
ticketing where authorised, football media and data services). Add an ad-server abstraction
and campaign reporting when direct inventory and advertiser demand justify it.

Google describes AdSense as an automated ad network for publishers seeking simple ad delivery,
while Google Ad Manager is aimed at publishers with meaningful direct sales and multi-network
inventory. AdSense may be a useful later demand source, but Google classifies online gambling
affiliate pages, sports picks and betting tips as restricted inventory. Do not assume
betting-prediction pages can receive unrestricted AdSense demand. Obtain a publisher-policy
review before enabling ad tags on pages containing gambling-related content or links.

## Google AdSense onboarding

1. Visit https://adsense.google.com/start/ and sign in using the Google account that will
   own Chezaport's publisher account.
2. Add https://chezaport-web.onrender.com as the site. Select Kenya as the payment country
   only if the payee resides there and can receive Google's verification PIN; Google says
   this country cannot later be changed.
3. Complete payee details and the site ownership verification requested in the AdSense Sites
   workflow. Wait for Google's review and a Ready status.
4. Open Ads -> By ad unit -> Display ads. Create responsive units named
   chezaport_top_banner, chezaport_in_feed, chezaport_sidebar and chezaport_bottom_banner.
   Save each unit and choose Save and get code.
5. The publisher ID is the ca-pub-... value in the site-wide code. Each ad unit has a
   separate numeric data-ad-slot value. Never substitute the publisher ID for a slot ID.
   Once the publisher ID is configured with ADS_PROVIDER=adsense, Chezaport publishes the
   matching root-level ads.txt seller declaration even while ad delivery remains disabled;
   this allows the file to be crawled before the consent and ad-serving gates are opened.
6. Keep delivery disabled until site approval, policy review, privacy disclosures and
   appropriate consent integration are complete. For personalized ads in EEA, UK and
   Switzerland, Google requires a Google-certified CMP integrated with IAB TCF.
7. Only then configure protected Render variables:
   ADS_ENABLED=true
   ADS_PROVIDER=adsense
   ADSENSE_PUBLISHER_ID=ca-pub-XXXXXXXXXXXXXXXX
   ADSENSE_SLOT_TOP_BANNER=<numeric-slot-id>
   ADSENSE_SLOT_IN_FEED=<numeric-slot-id>
   ADSENSE_SLOT_SIDEBAR=<numeric-slot-id>
   ADSENSE_SLOT_BOTTOM_BANNER=<numeric-slot-id>
   ADS_CONSENT_PLATFORM_READY=true
   Never commit IDs or secrets to Git.

Official guides:
- https://support.google.com/adsense/answer/7402253
- https://support.google.com/adsense/answer/9274025
- https://support.google.com/publisherpolicies/answer/10437963
- https://support.google.com/adsense/answer/13554020

## 1xPartners affiliate integration

The authenticated partner portal was accessed in the publisher's existing Brave session.
Chezaport's website entry was selected and the portal successfully generated five active
USD tracking links for the Kenya campaign. Website ID: `6426458`. Generated link IDs began
at `7252716`; the dashboard listed the generated records as active.

| Placement | SubID |
|---|---|
| Homepage header | `kenya_header` |
| Match predictions | `kenya_match_predictions` |
| Fixture analysis | `kenya_fixture_analysis` |
| Competition analytics | `kenya_competition_page` |
| Mobile banner | `kenya_mobile_banner` |

The corresponding tracking URLs are stored in Render's `AFFILIATE_CAMPAIGNS` environment
variable, not in frontend source. The API exposes `/api/v1/monetization/affiliates` and a
placement-specific redirect at `/api/v1/monetization/affiliate/{placement}`. Only links
configured for the request's edge-resolved country are returned. Unknown GEOs, unsupported
placements, invalid destinations and countries without configured campaigns fail closed.
The redirect validates HTTPS and the 1xPartners tracking hostname and emits an
`affiliate_click` structured log event with country and placement. Partner conversion,
registration and commission reporting remains authoritative in the 1xPartners dashboard.

The publisher confirmed that Kenya's relevant approvals have been completed. That is an
operator-provided compliance assertion; the underlying licence, GRA approval and KFCB
classification documents were not independently inspected in this development session.
Keep the Kenya campaign limited to the approved operator, product, destination domain,
creative and audience conditions. Do not extrapolate Kenya approval to another country.
Add a country to `AFFILIATE_CAMPAIGNS` only after its campaign GEO, operator licence,
advertising approval, creative classification and local audience restrictions are confirmed.

### Runtime configuration

Set these protected Render variables (the JSON value is a single environment variable):

```dotenv
AFFILIATE_ENABLED=true
AFFILIATE_CAMPAIGNS={"KE":{"homepage_header":"https://szxfyykhub2g.com/L?tag=d_6426458m_2804c_kenya_header&site=6426458&ad=2804","match_predictions":"https://szxfyykhub2g.com/L?tag=d_6426458m_2804c_kenya_match_predictions&site=6426458&ad=2804","fixture_analysis":"https://szxfyykhub2g.com/L?tag=d_6426458m_2804c_kenya_fixture_analysis&site=6426458&ad=2804","competition_page":"https://szxfyykhub2g.com/L?tag=d_6426458m_2804c_kenya_competition_page&site=6426458&ad=2804","mobile_banner":"https://szxfyykhub2g.com/L?tag=d_6426458m_2804c_kenya_mobile_banner&site=6426458&ad=2804"}}
```

The current public Render hostname is `chezaport-web.onrender.com`. The affiliate API does not
infer a visitor's country from that hostname or from a user-supplied query parameter. For
production GEO routing, put the site behind a trusted CDN/proxy that supplies a country header
such as Cloudflare `CF-IPCountry`, and inject `X-Chezaport-Geo-Token` using a Worker secret.
The repository includes `cloudflare/chezaport-geo-worker.js` as the origin proxy. Route the
custom domain through that Worker, set its `CHEZAPORT_GEO_TOKEN` secret to the same value as
Render `AFFILIATE_GEO_TOKEN`, and keep the Render origin as `chezaport-web.onrender.com`.
The Worker overwrites visitor-supplied GEO headers with Cloudflare edge country data. Without
the Worker route and matching secret, affiliate placements remain hidden and redirects return
404. Do not configure an all-country fallback to a Kenya campaign. Do not configure an all-country fallback to a Kenya campaign.

Display advertising and affiliate marketing are independent revenue channels. Adsterra fixed
in-page units remain separate from 1xPartners referrals. The affiliate disclosure is visible
on every offer. Do not enable popunders, social bars, forced redirects, incentivised traffic,
misleading odds, guaranteed-win claims or promotions directed at minors.

Partner portal: https://multi.1xpartners.com/partner

## Release gates

- Automated tests pass on supported Python versions.
- No forecast is emitted below the sample threshold.
- The endpoint is read-only and only uses matches before kick-off.
- The UI labels the engine as statistical and experimental, not a real LLM.
- Affiliate placements are only delivered for explicitly configured, trusted GEOs and approved campaigns.
- AdSense delivery remains gated on publisher approval and the required consent integration; Adsterra fixed in-page units are independently operator-enabled.
