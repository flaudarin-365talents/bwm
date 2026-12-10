import pytest

from bwm import BWMInput, compute_weights


def test_two_criteria() -> None:
    result = compute_weights(
        BWMInput(
            criteria=["B", "W"],
            best="B",
            worst="W",
            best_to_others={"W": 4},
            others_to_worst={"B": 4},
        )
    )
    assert result.weights == pytest.approx({"B": 0.8, "W": 0.2})
    assert result.xi == pytest.approx(0, abs=1e-9)
    assert result.unique


def test_fully_consistent_input() -> None:
    result = compute_weights(
        BWMInput(
            criteria=["A", "B", "C", "D"],
            best="A",
            worst="D",
            best_to_others={"B": 2, "C": 4, "D": 8},
            others_to_worst={"A": 8, "B": 4, "C": 2},
        )
    )
    assert result.xi == pytest.approx(0, abs=1e-7)
    assert result.consistency_ratio == pytest.approx(0, abs=1e-7)
    assert result.weights == pytest.approx({"A": 8 / 15, "B": 4 / 15, "C": 2 / 15, "D": 1 / 15})
    assert result.unique


def test_all_equal_when_best_over_worst_is_one() -> None:
    result = compute_weights(
        BWMInput(
            criteria=["A", "B", "C"],
            best="A",
            worst="C",
            best_to_others={"B": 1, "C": 1},
            others_to_worst={"A": 1, "B": 1},
        )
    )
    assert result.weights == pytest.approx({"A": 1 / 3, "B": 1 / 3, "C": 1 / 3})
    assert result.consistency_index == 0
    assert result.consistency_ratio == 0
    assert result.unique


def test_multiple_optimal_solutions() -> None:
    # B is inconsistent (3 x 5 ≠ 8) and drives ξ*; C (2 x 4 = 8) keeps some freedom.
    result = compute_weights(
        BWMInput(
            criteria=["A", "B", "C", "D"],
            best="A",
            worst="D",
            best_to_others={"B": 3, "C": 2, "D": 8},
            others_to_worst={"A": 8, "B": 5, "C": 4},
        )
    )
    assert not result.unique
    assert result.weight_intervals["C"].upper - result.weight_intervals["C"].lower > 0.01
    for name, weight in result.weights.items():
        interval = result.weight_intervals[name]
        assert interval.lower - 1e-9 <= weight <= interval.upper + 1e-9
    assert sum(result.weights.values()) == pytest.approx(1.0)
    assert 0 < result.consistency_ratio < 1


def test_weights_achieve_reported_xi(example1: BWMInput) -> None:
    result = compute_weights(example1)
    w = result.weights
    deviations = [
        abs(w["cost"] / w["load flexibility"] - 8),
        abs(w["cost"] / w["accessibility"] - 2),
        abs(w["accessibility"] / w["load flexibility"] - 5),
    ]
    assert max(deviations) == pytest.approx(result.xi)


def test_tolerance_must_be_positive(example1: BWMInput) -> None:
    with pytest.raises(ValueError):
        compute_weights(example1, tol=0)
