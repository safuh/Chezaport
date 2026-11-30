"""Tests for chronological prediction-model evaluation."""

from datetime import UTC, datetime, timedelta

from chezaport.sports.services.prediction_backtest import walk_forward_backtest


def sample_fixtures() -> list[dict[str, object]]:
    pairings = [
        ("a", "b"),
        ("c", "d"),
        ("a", "c"),
        ("b", "d"),
        ("a", "d"),
        ("b", "c"),
    ]
    start = datetime(2026, 1, 1, tzinfo=UTC)
    rows = []
    for index in range(24):
        home, away = pairings[index % len(pairings)]
        rows.append(
            {
                "fixture_id": f"fixture-{index}",
                "kickoff_at": start + timedelta(days=index),
                "home_team_id": home,
                "away_team_id": away,
                "home_score": index % 4,
                "away_score": (index + 1) % 3,
            }
        )
    return rows


def test_walk_forward_backtest_reports_metrics_and_coverage() -> None:
    result = walk_forward_backtest(sample_fixtures())

    assert result["status"] == "limited_sample"
    assert result["forecasts_scored"] > 0
    assert result["fixtures_skipped_for_history"] > 0
    assert 0 <= result["metrics"]["most_likely_outcome_accuracy"] <= 1
    assert result["metrics"]["multiclass_brier_score"] >= 0
    assert result["metrics"]["log_loss"] >= 0
    assert result["home_win_calibration"]
    assert result["baseline_metrics"]["multiclass_brier_score"] >= 0
    assert "multiclass_brier_improvement" in result["model_vs_baseline"]
    assert result["calibration_status"] == (
        "walk_forward_evaluated_against_baseline_not_yet_production_approved"
    )


def test_walk_forward_forecasts_do_not_use_future_results() -> None:
    original = sample_fixtures()
    changed_future = sample_fixtures()
    for row in changed_future[7:]:
        row["home_score"] = 8
        row["away_score"] = 0

    first = walk_forward_backtest(original)["records"][0]
    changed_first = walk_forward_backtest(changed_future)["records"][0]

    assert first["fixture_id"] == changed_first["fixture_id"]
    assert first["probabilities"] == changed_first["probabilities"]
    assert first["expected_goals"] == changed_first["expected_goals"]
    assert first["baseline_probabilities"] == changed_first["baseline_probabilities"]


def test_walk_forward_backtest_rejects_sparse_history() -> None:
    rows = sample_fixtures()[:3]
    result = walk_forward_backtest(rows)

    assert result["status"] == "insufficient_data"
    assert result["forecasts_scored"] == 0
    assert result["records"] == []
