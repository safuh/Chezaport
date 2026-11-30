# Chezaport Intelligence, Advertising and Partner Operations

## Statistical match intelligence

The first match analyst is deterministic and non-generative. It uses a venue-adjusted,
recency-weighted Poisson goal model built from completed fixtures in the same competition
and season, strictly before the target kick-off.

It reports 1X2 probabilities, expected goals, goal totals, both-teams-to-score, likely
scorelines, sample coverage and historical starter candidates. Candidates are linked
provider-confirmed starters from up to five recent fixtures; they are not a confirmed XI.
Injuries, suspensions, tactical changes, weather and travel are not modelled.

The minimum data gate is six completed competition matches and three matches for each team.
Sparse samples return an explicit insufficient-data state rather than invented probabilities.
The first release is not back-tested or calibrated. Before calling it predictive-grade, run
chronological rolling-origin evaluation and report Brier score, log loss, calibration curves,
goal-count error and coverage by competition/season. Persist model version, training cutoff
and feature provenance with future forecasts. The interface is AI-analyst styled, but this
is a statistical model, not a language model.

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

## 1xPartners onboarding: due diligence before promotion

The user supplied https://multi.1xpartners.com/partner. Automated page retrieval was unavailable
during this session, and the logged-in Brave browser could not be inspected because the
registered Desktop Commander device was offline. Do not assume a different 1x affiliate domain
is the same service. Confirm the exact domain and contracting entity through an independently
verified official 1xBet contact before entering identity, tax or payout information.

Before publishing any tracking link:
1. Ask the affiliate manager to confirm in writing that Chezaport and the target territories,
   especially Kenya, are eligible and that the operator's local licence covers the destination
   domain and product.
2. Obtain the operator's legal entity, Kenyan licence number and regulator verification details;
   confirm whether the publisher itself needs registration, approval or a permit.
3. Obtain written territory-specific terms, commission schedule, attribution/cookie rules,
   prohibited traffic sources, creative approvals, chargeback rules, payout thresholds/methods,
   tax documentation and termination clauses.
4. Ask whether each banner, link, editorial placement and campaign must be submitted to the
   Gambling Regulatory Authority and Kenya Film Classification Board before publication.
   Do not infer that the operator's licence automatically authorises the publisher.
5. Obtain approved creatives and mandatory licence, responsible-gambling, helpline, age and
   operator disclosures. Do not put betting promotions in youth-oriented content or imply
   predictions guarantee winnings.
6. Create tracking links and SubIDs only after approval. Test attribution and server-to-server
   postbacks with test traffic, then reconcile clicks, registrations and qualifying events.
7. Keep outbound links disabled until legal and partner approval are documented. Do not use
   cloaking, forced redirects, pop-unders, incentivised registrations or spam.

Kenya's Gambling Control Act and Gambling Control (Advertising) Regulations, 2026 require
regulatory approval for gambling advertising and classification of approved electronic
advertisements before distribution. The regulations specify warnings and operator details
and prohibit calls to action. Obtain Kenyan legal advice and written regulator/partner
confirmation before activating this channel.

Legal references:
- https://kenyalaw.org/akn/ke/act/2025/14/
- https://kenyalaw.org/akn/ke/act/ln/2026/114/eng@2026-06-29

## Release gates

- Automated tests pass on supported Python versions.
- No forecast is emitted below the sample threshold.
- The endpoint is read-only and only uses matches before kick-off.
- The UI labels the engine as statistical and experimental, not a real LLM.
- No affiliate promotion is active without verified territory rights and written compliance.
- Ad delivery remains off until publisher approval and consent requirements are satisfied.
