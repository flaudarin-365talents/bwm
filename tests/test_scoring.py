import pytest

from bwm import DecisionProblem, score_alternatives
from bwm.scoring import rank

CRITERIA = {
    "criteria": ["load flexibility", "accessibility", "cost"],
    "best": "cost",
    "worst": "load flexibility",
    "best_to_others": {"load flexibility": 8, "accessibility": 2},
    "others_to_worst": {"accessibility": 5, "cost": 8},
}


def test_score_alternatives() -> None:
    problem = DecisionProblem.model_validate(
        {
            "criteria": CRITERIA,
            "alternatives": ["truck", "rail", "ship"],
            "evaluations": {
                "load flexibility": {
                    "type": "scores",
                    "scores": {"truck": 0.5, "rail": 0.3, "ship": 0.2},
                },
                "accessibility": {
                    "type": "scores",
                    "scores": {"truck": 0.6, "rail": 0.3, "ship": 0.1},
                },
                "cost": {
                    "type": "comparisons",
                    "best": "ship",
                    "worst": "truck",
                    "best_to_others": {"rail": 2, "truck": 4},
                    "others_to_worst": {"rail": 2, "ship": 4},
                },
            },
        }
    )
    result = score_alternatives(problem)

    w = result.criteria_result.weights
    p_cost = result.alternative_results["cost"].weights
    assert p_cost == pytest.approx({"ship": 4 / 7, "rail": 2 / 7, "truck": 1 / 7})
    assert set(result.alternative_results) == {"cost"}
    assert result.performance["cost"] == p_cost
    expected_truck = (
        w["load flexibility"] * 0.5 + w["accessibility"] * 0.6 + w["cost"] * p_cost["truck"]
    )
    assert result.scores["truck"] == pytest.approx(expected_truck)
    assert sum(result.scores.values()) == pytest.approx(1.0)  # every p column sums to 1 here
    assert [r.alternative for r in result.ranking] == ["ship", "truck", "rail"]
    assert [r.rank for r in result.ranking] == [1, 2, 3]
    assert result.unique


def test_unique_flag_propagates_from_alternatives() -> None:
    problem = DecisionProblem.model_validate(
        {
            "criteria": {
                "criteria": ["c1", "c2"],
                "best": "c1",
                "worst": "c2",
                "best_to_others": {"c2": 3},
                "others_to_worst": {"c1": 3},
            },
            "alternatives": ["A", "B", "C", "D"],
            "evaluations": {
                "c1": {
                    "type": "comparisons",
                    "best": "A",
                    "worst": "D",
                    "best_to_others": {"B": 3, "C": 2, "D": 8},
                    "others_to_worst": {"A": 8, "B": 5, "C": 4},
                },
                "c2": {"type": "scores", "scores": {"A": 0.25, "B": 0.25, "C": 0.25, "D": 0.25}},
            },
        }
    )
    result = score_alternatives(problem)
    assert result.criteria_result.unique
    assert not result.alternative_results["c1"].unique
    assert not result.unique


def test_competition_ranking_with_ties() -> None:
    ranking = rank({"a": 0.2, "b": 0.4, "c": 0.2, "d": 0.2 - 1e-12, "e": 0.1})
    assert [(r.alternative, r.rank) for r in ranking] == [
        ("b", 1),
        ("a", 2),
        ("c", 2),
        ("d", 2),
        ("e", 5),
    ]
