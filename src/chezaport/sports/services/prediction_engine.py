"""Transparent, deterministic football match forecasting.

This is a statistical baseline, not a language model. It estimates goal rates
from strictly pre-kick-off completed fixtures and exposes sample coverage and
calibration status alongside every forecast.
"""

from __future__ import annotations

from math import exp
from typing import Any

MODEL_NAME = "Poisson venue-adjusted rates"
MODEL_VERSION = "1.0.0"
MAX_GOALS = 8
PRIOR_STRENGTH = 5.0


def _weighted_average(values: list[tuple[float, float]], prior: float, baseline: float) -> float:
    weight = sum(item[1] for item in values)
    total = sum(value * item_weight for value, item_weight in values)
    return (total + prior * baseline) / (weight + prior) if weight + prior else baseline


def _poisson(rate: float) -> list[float]:
    probabilities = [exp(-rate)]
    for goals in range(1, MAX_GOALS + 1):
        probabilities.append(probabilities[-1] * rate / goals)
    total = sum(probabilities)
    return [value / total for value in probabilities]


def build_fixture_forecast(
    *, home_team_id: str, away_team_id: str, observations: list[dict[str, Any]]
) -> dict[str, Any]:
    """Build 1X2, expected-goal, totals, BTTS and scoreline probabilities.

    Observations must be sorted newest first and contain only completed matches
    before the target kick-off. A 0.88 exponential recency weight is used.
    """
    matches: list[dict[str, Any]] = []
    for row in observations:
        try:
            home_goals = int(row["home_score"])
            away_goals = int(row["away_score"])
            home_id = str(row["home_team_id"])
            away_id = str(row["away_team_id"])
        except (KeyError, TypeError, ValueError):
            continue
        if home_goals < 0 or away_goals < 0 or home_id == away_id:
            continue
        matches.append(
            {
                "home_team_id": home_id,
                "away_team_id": away_id,
                "home_goals": home_goals,
                "away_goals": away_goals,
            }
        )

    home_matches = [
        r for r in matches if r["home_team_id"] == home_team_id or r["away_team_id"] == home_team_id
    ]
    away_matches = [
        r for r in matches if r["home_team_id"] == away_team_id or r["away_team_id"] == away_team_id
    ]
    if len(matches) < 6 or len(home_matches) < 3 or len(away_matches) < 3:
        return {
            "status": "insufficient_data",
            "message": (
                "At least six completed competition matches and three matches for "
                "each team are required. No forecast has been fabricated."
            ),
            "model": MODEL_NAME,
            "model_version": MODEL_VERSION,
            "sample": {
                "competition_matches": len(matches),
                "home_team_matches": len(home_matches),
                "away_team_matches": len(away_matches),
            },
            "calibration_status": "walk_forward_evaluated_not_calibrated",
        }

    weighted_home = [(r["home_goals"], 0.88**i) for i, r in enumerate(matches)]
    weighted_away = [(r["away_goals"], 0.88**i) for i, r in enumerate(matches)]
    league_home = max(0.2, sum(v * w for v, w in weighted_home) / sum(w for _, w in weighted_home))
    league_away = max(0.2, sum(v * w for v, w in weighted_away) / sum(w for _, w in weighted_away))

    def rates(team_id: str, venue: str) -> tuple[float, float]:
        if venue == "home":
            selected = [r for r in matches if r["home_team_id"] == team_id]
            score_key, concede_key = "home_goals", "away_goals"
            score_base, concede_base = league_home, league_away
        else:
            selected = [r for r in matches if r["away_team_id"] == team_id]
            score_key, concede_key = "away_goals", "home_goals"
            score_base, concede_base = league_away, league_home
        if len(selected) < 2:
            selected = [
                r for r in matches if r["home_team_id"] == team_id or r["away_team_id"] == team_id
            ]
            scored = [
                (
                    r["home_goals"] if r["home_team_id"] == team_id else r["away_goals"],
                    0.88**i,
                )
                for i, r in enumerate(selected)
            ]
            conceded = [
                (
                    r["away_goals"] if r["home_team_id"] == team_id else r["home_goals"],
                    0.88**i,
                )
                for i, r in enumerate(selected)
            ]
            score_base = concede_base = (league_home + league_away) / 2
        else:
            scored = [(r[score_key], 0.88**i) for i, r in enumerate(selected)]
            conceded = [(r[concede_key], 0.88**i) for i, r in enumerate(selected)]
        return (
            _weighted_average(scored, PRIOR_STRENGTH, score_base),
            _weighted_average(conceded, PRIOR_STRENGTH, concede_base),
        )

    home_attack, home_defence = rates(home_team_id, "home")
    away_attack, away_defence = rates(away_team_id, "away")
    expected_home = max(0.15, min(4.5, home_attack * away_defence / league_home))
    expected_away = max(0.15, min(4.5, away_attack * home_defence / league_away))
    home_dist, away_dist = _poisson(expected_home), _poisson(expected_away)

    home_win = draw = away_win = btts = 0.0
    totals = [0.0] * (2 * MAX_GOALS + 1)
    scorelines: list[dict[str, Any]] = []
    for hg, hp in enumerate(home_dist):
        for ag, ap in enumerate(away_dist):
            probability = hp * ap
            totals[hg + ag] += probability
            if hg > ag:
                home_win += probability
            elif hg == ag:
                draw += probability
            else:
                away_win += probability
            if hg > 0 and ag > 0:
                btts += probability
            scorelines.append({"score": f"{hg}-{ag}", "probability": probability})
    scorelines.sort(key=lambda item: item["probability"], reverse=True)
    confidence = (
        "moderate"
        if len(home_matches) >= 6 and len(away_matches) >= 6 and len(matches) >= 18
        else "low"
    )
    return {
        "status": "ready",
        "model": MODEL_NAME,
        "model_version": MODEL_VERSION,
        "probabilities": {
            "home_win": round(home_win, 6),
            "draw": round(draw, 6),
            "away_win": round(away_win, 6),
        },
        "expected_goals": {
            "home": round(expected_home, 2),
            "away": round(expected_away, 2),
            "total": round(expected_home + expected_away, 2),
        },
        "goals": {
            "over_1_5": round(sum(totals[2:]), 6),
            "over_2_5": round(sum(totals[3:]), 6),
            "over_3_5": round(sum(totals[4:]), 6),
            "both_teams_to_score": round(btts, 6),
        },
        "top_scorelines": [
            {"score": item["score"], "probability": round(item["probability"], 6)}
            for item in scorelines[:5]
        ],
        "sample": {
            "competition_matches": len(matches),
            "home_team_matches": len(home_matches),
            "away_team_matches": len(away_matches),
        },
        "confidence": confidence,
        "confidence_definition": "Sample coverage only; not a calibrated confidence interval.",
        "calibration_status": "walk_forward_evaluated_not_calibrated",
        "limitations": [
            "Same competition and season only; promoted teams may have sparse samples.",
            "No injuries, suspensions, weather, travel, tactical or market-odds features.",
            "Probabilities are experimental and must be chronologically back-tested.",
        ],
    }
