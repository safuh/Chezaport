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

## 1xPartners onboarding: due diligence before promotion

The public 1xPartners website at https://1xpartners.com links its Register / Become a
partner buttons to the supplied multi.1xpartners.com platform. The affiliate platform is the
correct first-party route; use the official homepage if a direct deep link does not load:
https://multi.1xpartners.com/partner

I could not complete an inspection of the authenticated dashboard in Brave because the
Desktop Commander connection dropped during browser navigation. No credentials, payout
details or account-specific values were read or changed.

### What 1xPartners publicly advertises

Its public FAQ states:
- Cooperation models: RevShare, CPA and Hybrid. The FAQ gives 15-40% RevShare depending on
  geography and referred-player volume; the homepage headline advertises up to 45%. Treat the
  exact Kenya rate as negotiable and obtain it in the written offer.
- RevShare has negative commission / negative carryover. Understand how losses, chargebacks,
  player value and negative balances roll forward before signing.
- Minimum withdrawal: USD 30; the public FAQ says automatic payouts are processed every Tuesday.
- Default account limit: one partner account.
- Public FAQ says account access is normally provided within 24 hours and a personal manager
  contacts the partner within 48 hours.
- It says traffic sources are generally accepted except intellectual-property violations,
  incentivised traffic and fraudulent traffic.

These are the program's published claims, not a guarantee of acceptance, Kenya eligibility,
payment availability or the terms offered to this publisher. Confirm everything in the current
contract and the authenticated dashboard.

### Recommended onboarding sequence

1. Start from the official 1xPartners homepage and choose Register / Become a partner. Use the
   supplied multi.1xpartners.com partner page only after confirming the browser address bar ends
   exactly in 1xpartners.com.
2. Register once using the legal publisher / business identity, a controlled business email,
   correct country, and a payout method held in the same legal name. Do not create duplicate
   accounts.
3. Describe Chezaport accurately: independent football information and statistical analysis;
   provide the live website URL, actual traffic channels, target territories, audience age profile,
   planned placements and current audience metrics. Do not invent traffic volume or claim
   audiences you do not have.
4. Complete identity/business and payment verification only inside the confirmed first-party
   portal. Enable account security protections available to you; use a unique password and
   protect the registered email account with MFA.
5. When the manager contacts you, request the Kenya-specific written commercial offer:
   RevShare percentage, CPA qualifying event and rate, Hybrid calculation, negative carryover,
   attribution window, cookie duration, cross-device attribution, excluded traffic, sub-ID
   support, payment method, currency, minimum payout, fees, payout schedule, tax treatment,
   account suspension and termination provisions.
6. Request approved creatives and the current list of eligible countries, products and domains.
   Ask for written confirmation whether 1xBet can be promoted to Kenyan visitors and provide
   the current Kenyan operating licence and GRA approval evidence for the exact destination URL.
7. Only after legal approval, generate a campaign-specific tracking link and SubID for each
   Chezaport placement. Ask the manager whether server-to-server postbacks are supported and
   request the integration specification. Test clicks and conversion attribution before launch.
8. Keep links, banners and affiliate redirects disabled until the legal and partner checks are
   documented. Do not use cloaking, forced redirects, pop-unders, incentivised registrations,
   misleading odds, guaranteed-win claims or promotions directed at minors.

### Kenya-specific stop condition — do not promote 1xBet yet

A current report of the Gambling Regulatory Authority's 2 November 2026 2026/27 clearance list
states that 1xBet was not among the 11 operators listed at that date. Older 2025/26 licence
references are not proof of a current 2026/27 licence. This is a material reason to keep all
Kenya-targeted 1xBet links and creatives disabled until the Gambling Regulatory Authority
confirms in writing that the operator and exact destination domain are currently licensed and
authorised. Confirm directly with GRA; do not rely solely on an affiliate manager or old licence
number. This is a legal compliance gate, not an assumption that the status can never change.

Kenya's Gambling Control (Advertising) Regulations, 2026 require written Authority approval
for gambling advertisements at least seven days before the planned start, and approved digital
advertisements must be classified by the Kenya Film Classification Board before distribution.
Media owners/platforms must ensure both approval and classification. The regulations specify
warnings and operator details, restrict audiences, prohibit calls to action and prohibit content
that appeals to minors. Ask Kenyan counsel and GRA to determine whether each affiliate link,
editorial placement, native advert or banner is an advertisement requiring approval.

Official / primary references:
- 1xPartners public program and FAQ: https://1xpartners.com/
- Partner registration platform: https://multi.1xpartners.com/partner
- Kenya Gambling Control Act: https://kenyalaw.org/akn/ke/act/2025/14/
- Kenya Gambling Control (Advertising) Regulations, 2026:
  https://kenyalaw.org/akn/ke/act/ln/2026/114/eng@2026-06-29
- GRA website: https://gra.go.ke/

## Release gates

- Automated tests pass on supported Python versions.
- No forecast is emitted below the sample threshold.
- The endpoint is read-only and only uses matches before kick-off.
- The UI labels the engine as statistical and experimental, not a real LLM.
- No affiliate promotion is active without verified territory rights and written compliance.
- Ad delivery remains off until publisher approval and consent requirements are satisfied.
