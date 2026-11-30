"""Chronological evaluation utilities for the experimental match model."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from math import log
from typing import Any

from chezaport.sports.services.prediction_engine import build_fixture_forecast


def walk_forward_backtest(
    observations: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Evaluate forecasts using only fixtures completed strictly before each target.

    Input rows must contain kickoff_at, fixture_id, team IDs and final scores.
    The function sorts chronologically and returns each scored forecast so the
    caller can inspect temporal coverage and reproduce aggregate metrics.
    """
    rows = sorted(
        (
            row
            for row in observations
            if isinstance(row.get("kickoff_at"), datetime)
            and row.get("home_score") is not None
            and row.get("away_score") is not None
        ),
        key=lambda row: (row["kickoff_at"], str(row.get("fixture_id", ""))),
    )
    records: list[dict[str, Any]] = []
    skipped = 0

    for target in rows:
        kickoff = target["kickoff_at"]
        history = [row for row in rows if row["kickoff_at"] < kickoff]
        history.reverse()
        forecast = build_fixture_forecast(
            home_team_id=str(target["home_team_id"]),
            away_team_id=str(target["away_team_id"]),
            observations=[
                {
                    "home_team_id": str(row["home_team_id"]),
                    "away_team_id": str(row["away_team_id"]),
                    "home_score": row["home_score"],
                    "away_score": row["away_score"],
                }
                for row in history
            ],
        )
        if forecast["status"] != "ready":
            skipped += 1
            continue

        home_goals = int(target["home_score"])
        away_goals = int(target["away_score"])
        actual = (
            "home_win"
            if home_goals > away_goals
            else "away_win"
            if home_goals < away_goals
            else "draw"
        )
        probabilities = forecast["probabilities"]
        actual_total = home_goals + away_goals
        actual_over_2_5 = actual_total > 2
        actual_btts = home_goals > 0 and away_goals > 0
        prior_home_wins = sum(
            int(int(row["home_score"]) > int(row["away_score"])) for row in history
        )
        prior_draws = sum(int(int(row["home_score"]) == int(row["away_score"])) for row in history)
        prior_away_wins = len(history) - prior_home_wins - prior_draws
        prior_count = len(history)
        baseline_probabilities = {
            "home_win": (prior_home_wins + 1) / (prior_count + 3),
            "draw": (prior_draws + 1) / (prior_count + 3),
            "away_win": (prior_away_wins + 1) / (prior_count + 3),
        }
        prior_over_2_5 = sum(
            int(int(row["home_score"]) + int(row["away_score"]) > 2) for row in history
        )
        prior_btts = sum(
            int(int(row["home_score"]) > 0 and int(row["away_score"]) > 0) for row in history
        )
        baseline_over_2_5 = (prior_over_2_5 + 1) / (prior_count + 2)
        baseline_btts = (prior_btts + 1) / (prior_count + 2)
        records.append(
            {
                "fixture_id": str(target.get("fixture_id", "")),
                "kickoff_at": kickoff,
                "actual": actual,
                "probabilities": probabilities,
                "baseline_probabilities": baseline_probabilities,
                "expected_goals": forecast["expected_goals"],
                "over_2_5_probability": forecast["goals"]["over_2_5"],
                "btts_probability": forecast["goals"]["both_teams_to_score"],
                "baseline_over_2_5_probability": baseline_over_2_5,
                "baseline_btts_probability": baseline_btts,
                "actual_goals": {"home": home_goals, "away": away_goals},
                "actual_over_2_5": actual_over_2_5,
                "actual_btts": actual_btts,
            }
        )

    if not records:
        return {
            "status": "insufficient_data",
            "model": "Poisson venue-adjusted rates",
            "forecasts_scored": 0,
            "fixtures_skipped_for_history": skipped,
            "message": "No fixtures had enough strictly prior history to score.",
            "calibration_status": "not_evaluated",
            "records": [],
        }

    count = len(records)
    brier_1x2 = 0.0
    log_loss = 0.0
    over_2_5_brier = 0.0
    btts_brier = 0.0
    goals_absolute_error = 0.0
    outcome_hits = 0
    baseline_brier_1x2 = 0.0
    baseline_log_loss = 0.0
    baseline_over_2_5_brier = 0.0
    baseline_btts_brier = 0.0
    baseline_outcome_hits = 0
    for row in records:
        probabilities = row["probabilities"]
        actual = row["actual"]
        brier_1x2 += sum(
            (probabilities[key] - float(key == actual)) ** 2
            for key in ("home_win", "draw", "away_win")
        )
        log_loss -= log(max(1e-12, probabilities[actual]))
        baseline_probabilities = row["baseline_probabilities"]
        baseline_brier_1x2 += sum(
            (baseline_probabilities[key] - float(key == actual)) ** 2
            for key in ("home_win", "draw", "away_win")
        )
        baseline_log_loss -= log(max(1e-12, baseline_probabilities[actual]))
        baseline_over_2_5_brier += (
            row["baseline_over_2_5_probability"] - float(row["actual_over_2_5"])
        ) ** 2
        baseline_btts_brier += (row["baseline_btts_probability"] - float(row["actual_btts"])) ** 2
        baseline_outcome_hits += int(
            max(baseline_probabilities, key=baseline_probabilities.get) == actual
        )
        over_probability = row["over_2_5_probability"]
        over_2_5_brier += (over_probability - float(row["actual_over_2_5"])) ** 2
        btts_probability = row["btts_probability"]
        btts_brier += (btts_probability - float(row["actual_btts"])) ** 2
        goals_absolute_error += abs(
            row["expected_goals"]["total"]
            - row["actual_goals"]["home"]
            - row["actual_goals"]["away"]
        )
        outcome_hits += int(max(probabilities, key=probabilities.get) == actual)

    calibration_bins = []
    for lower in (0.0, 0.2, 0.4, 0.6, 0.8):
        upper = lower + 0.2
        bucket = [
            row
            for row in records
            if lower <= row["probabilities"]["home_win"] < upper
            or (upper == 1.0 and row["probabilities"]["home_win"] == 1.0)
        ]
        if bucket:
            calibration_bins.append(
                {
                    "lower": lower,
                    "upper": upper,
                    "count": len(bucket),
                    "mean_predicted_home_win": sum(
                        row["probabilities"]["home_win"] for row in bucket
                    )
                    / len(bucket),
                    "observed_home_win_rate": sum(row["actual"] == "home_win" for row in bucket)
                    / len(bucket),
                }
            )

    model_metrics = {
        "multiclass_brier_score": brier_1x2 / count,
        "log_loss": log_loss / count,
        "over_2_5_brier_score": over_2_5_brier / count,
        "both_teams_to_score_brier_score": btts_brier / count,
        "total_goals_mean_absolute_error": goals_absolute_error / count,
        "most_likely_outcome_accuracy": outcome_hits / count,
    }
    baseline_metrics = {
        "multiclass_brier_score": baseline_brier_1x2 / count,
        "log_loss": baseline_log_loss / count,
        "over_2_5_brier_score": baseline_over_2_5_brier / count,
        "both_teams_to_score_brier_score": baseline_btts_brier / count,
        "most_likely_outcome_accuracy": baseline_outcome_hits / count,
    }
    model_vs_baseline = {
        "multiclass_brier_improvement": (
            baseline_metrics["multiclass_brier_score"] - model_metrics["multiclass_brier_score"]
        ),
        "log_loss_improvement": baseline_metrics["log_loss"] - model_metrics["log_loss"],
        "over_2_5_brier_improvement": (
            baseline_metrics["over_2_5_brier_score"] - model_metrics["over_2_5_brier_score"]
        ),
        "btts_brier_improvement": (
            baseline_metrics["both_teams_to_score_brier_score"]
            - model_metrics["both_teams_to_score_brier_score"]
        ),
        "outcome_accuracy_improvement": (
            model_metrics["most_likely_outcome_accuracy"]
            - baseline_metrics["most_likely_outcome_accuracy"]
        ),
    }
    return {
        "status": "ready" if count >= 30 else "limited_sample",
        "model": "Poisson venue-adjusted rates",
        "model_version": "1.0.0",
        "forecasts_scored": count,
        "fixtures_skipped_for_history": skipped,
        "metrics": model_metrics,
        "baseline_metrics": baseline_metrics,
        "model_vs_baseline": model_vs_baseline,
        "baseline_description": (
            "Expanding historical competition outcome and goal-market frequencies "
            "with Laplace smoothing; uses only results before each target fixture."
        ),
        "home_win_calibration": calibration_bins,
        "calibration_status": "walk_forward_evaluated_against_baseline_not_yet_production_approved",
        "sample_period": {
            "from": records[0]["kickoff_at"],
            "to": records[-1]["kickoff_at"],
        },
        "records": records,
        "limitations": [
            "Chronological evaluation; simultaneous kick-offs are excluded from "
            "each other's history.",
            "Only the supplied competition and season are represented.",
            "A limited sample is not sufficient evidence of stable predictive performance.",
        ],
    }
