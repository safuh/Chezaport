"""Unit tests for the transparent Poisson match forecast engine."""

from chezaport.sports.services.prediction_engine import build_fixture_forecast


def observation(home: str, away: str, hg: int, ag: int) -> dict[str, object]:
    return {"home_team_id": home, "away_team_id": away, "home_score": hg, "away_score": ag}


def test_forecast_is_normalized_and_exposes_coverage() -> None:
    rows = [
        observation("a", "b", 2, 1),
        observation("c", "a", 0, 1),
        observation("b", "c", 1, 1),
        observation("a", "c", 3, 0),
        observation("b", "a", 0, 2),
        observation("c", "b", 1, 2),
        observation("a", "b", 1, 0),
        observation("c", "a", 1, 1),
        observation("b", "c", 2, 0),
    ]
    result = build_fixture_forecast(home_team_id="a", away_team_id="b", observations=rows)
    assert result["status"] == "ready"
    assert abs(sum(result["probabilities"].values()) - 1.0) < 0.00001
    assert 0 <= result["goals"]["over_2_5"] <= 1
    assert 0 <= result["goals"]["both_teams_to_score"] <= 1
    assert result["sample"]["competition_matches"] == 9
    assert result["calibration_status"] == "walk_forward_evaluated_not_calibrated"
    assert len(result["top_scorelines"]) == 5


def test_sparse_data_does_not_generate_probabilities() -> None:
    rows = [observation("a", "b", 1, 0), observation("b", "c", 1, 1), observation("c", "a", 0, 2)]
    result = build_fixture_forecast(home_team_id="a", away_team_id="b", observations=rows)
    assert result["status"] == "insufficient_data"
    assert "probabilities" not in result


def test_negative_scores_are_ignored() -> None:
    result = build_fixture_forecast(
        home_team_id="a",
        away_team_id="b",
        observations=[observation("a", "b", -1, 2)],
    )
    assert result["status"] == "insufficient_data"
    assert result["sample"]["competition_matches"] == 0
