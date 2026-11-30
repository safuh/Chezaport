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

## Kenya affiliate strategy

### Primary campaign: Jumia Affiliate / Influencer Partner

Jumia is the selected primary Kenya affiliate candidate for ChezaPort because it is an
established Kenyan e-commerce destination and its corporate site confirms an affiliate /
influencer partner programme using unique tracking links on websites, blogs and social
channels, with commission based on final delivered orders. The programme is not yet
connected to this application: no Jumia tracking URL, commission schedule, product feed or
affiliate account approval has been supplied or verified.

Onboarding entry point: https://jforce.jumia.co.ke/agreement

Use the Jumia account sign-in / affiliate onboarding flow. Once approved, create product or
category tracking links in the affiliate dashboard and record the exact tracking hostname(s).
Suitable ChezaPort product themes include football boots, training equipment, jerseys and
matchday accessories. Product availability, seller quality, delivery terms and current price
must be checked before publication. Do not claim Jumia endorses ChezaPort unless the
programme explicitly grants that right.

### Placement plan

- Website: contextual matchday-gear placements on the homepage, competition pages and
  relevant football explainers. Keep placements hidden until Jumia-issued links are configured.
- YouTube: add relevant product links to descriptions only where the video genuinely covers
  the product; disclose the affiliate relationship.
- Facebook: publish product roundups from the ChezaPort Page; avoid unsolicited messages.
- Telegram: use an opt-in brand channel and user-initiated bot interactions only. Do not
  message personal contacts or import address books.
- X: post concise product comparisons and matchday checklists, linking to the relevant
  ChezaPort page or approved Jumia tracking URL.

### Runtime configuration

The integration is fail-closed. Do not set it active until Jumia has approved the affiliate
account and supplied the tracking URLs. The exact host must be separately allowlisted; a
random or guessed tracking domain is rejected.

    AFFILIATE_ENABLED=false
    AFFILIATE_PROGRAM_NAME="Jumia Affiliate Partner"
    AFFILIATE_ALLOWED_HOSTS=[]
    AFFILIATE_CAMPAIGNS={}

After onboarding, configure the actual hostname(s) and partner-issued URLs. Example shape only
(not a real tracking URL):

    AFFILIATE_ALLOWED_HOSTS=["tracking-host-issued-by-jumia"]
    AFFILIATE_CAMPAIGNS={"KE":{"homepage_header":"https://tracking-host-issued-by-jumia/your-issued-link"}}

The API exposes /api/v1/monetization/affiliates and the placement-specific redirect
/api/v1/monetization/affiliate/{placement}. It returns placements only when the campaign is
enabled, Cloudflare resolves an eligible country, the placement is supported, and the
destination is HTTPS on an exact configured allowlisted hostname. No arbitrary visitor URL is
accepted. Keep click logs free of personal contact details.

### 1xPartners: paused pending compliance and promo-code confirmation

The existing 1xPartners campaign is not the primary campaign and must remain disabled for
Kenyan traffic until the Gambling Regulatory Authority approval, KFCB classification, operator
licence, approved creative, audience conditions and affiliate traffic terms have been reviewed.
The Gambling Control (Advertising) Regulations, 2026 require prior approval before promoting
gambling activity through electronic or other communication and require classification before
distribution. The regulations also prescribe mandatory warnings and prohibit calls to action,
minor-appealing content, testimonials and misleading claims. Do not attempt to bypass these
requirements or use cloaking, redirect chains, popunders or unapproved influencer content.

The 1xPartners FAQ states that an affiliate can create a promo code under Marketing Tools >
Promo Codes, or ask the assigned manager to create a personal code. The FAQ also says promo
codes attribute the referred player and that click-under, pop-under, incentivised and fraudulent
traffic are prohibited. No promo code has been created or verified for this account in this
development session; do not invent one. If the programme is later approved for use, retrieve
the actual code from the authenticated partner dashboard or request it from the manager, and
confirm the exact allowed GEO, creative and terms before using it.

### Revenue and compliance controls

- Keep non-gambling affiliate commerce separate from gambling-related campaigns.
- Display an affiliate disclosure adjacent to each commercial link.
- Never use popunders, click-under, forced redirects, fake engagement or incentivised traffic.
- Never promise income, guaranteed returns, guaranteed match outcomes or risk-free results.
- Do not target minors or use personal contacts for unsolicited marketing.
- Keep campaign attribution data aggregated; do not collect Telegram contact lists.
- No campaign is enabled by default. Each partner must have a documented approval state,
  tracking hostname, country eligibility and current terms.

## Adsterra integration reconciliation

The earlier publisher snippets supplied in chat contained these corrected identifiers:

- abscloud.org/1/d56187cc4d3abfe444ed0a9f69cf6ad7
- bauval.org/21/a4ca86484ccd7abdf62892b27e818505 with container
  container-a4ca86484ccd7abdf62892b27e818505
- bauval.org/14/8a27f612f3c4997d2b972ab114b7bcd5
- Direct-link destination araplhn.org/4/ffa231cc25df895d2a99566615615976

The application previously contained seven unrelated hard-coded keys and generated /21 and
/22 URLs from them. That was not a faithful implementation of the supplied snippet. The
integration has now been reduced to one native container unit using the supplied /21 key.
The old placeholder keys and /22 iframe loader are removed. Unused legacy ad-delivery hosts were also removed from the homepage Content Security Policy; only the native-unit delivery host remains allowlisted for a future verified activation.

The abscloud.org script is excluded because it is associated with a popunder format in
published examples; the araplhn.org direct-link URL is excluded because it is an external
redirect destination and is not needed for a native in-page banner. The /14 unit is also
excluded because its complete format and markup were not supplied. This is deliberately
conservative: 1xPartners prohibits click-under and pop-under traffic, and the user requested
privacy-preserving, non-intrusive advertising.

The corrected /21 identifier now matches the code's single container placement, but this
does not independently prove that the snippet remains active or approved in the publisher
account. Adsterra's own guide says to retrieve code from the approved website in the
publisher dashboard using Websites > [site] > Get code. Keep the gate closed until that
dashboard check is completed:

    ADS_ENABLED=false
    ADS_PROVIDER=none
    ADSTERRA_PUBLISHER_SNIPPETS_VERIFIED=false
    # After account verification only:
    # ADSTERRA_NATIVE_BANNER_KEY=a4ca86484ccd7abdf62892b27e818505

Do not enable Adsterra or add the /14, popunder or direct-link units based solely on a code
snippet pasted into chat. Keep the privacy notice aligned with the formats actually enabled.
Never put publisher credentials, cookies or session exports into source control or chat.

## Release gates

- Automated tests pass on supported Python versions.
- No forecast is emitted below the sample threshold.
- The endpoint is read-only and only uses matches before kick-off.
- The UI labels the engine as statistical and experimental, not a real LLM.
- Affiliate placements are only delivered for explicitly configured, trusted GEOs and approved campaigns.
- AdSense delivery remains gated on publisher approval and the required consent integration; Adsterra delivery remains gated on publisher-snippet verification and one configured native unit.
