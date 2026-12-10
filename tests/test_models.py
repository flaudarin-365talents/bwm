"""Validation of the BWM input (steps 1-4) and of the decision problem."""

from typing import Any

import pytest
from pydantic import ValidationError

from bwm import BWMInput, DecisionProblem


def valid_input(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "criteria": ["A", "B", "C"],
        "best": "A",
        "worst": "C",
        "best_to_others": {"B": 2, "C": 6},
        "others_to_worst": {"A": 6, "B": 3},
    }
    return data | overrides


def problems(data: dict[str, Any], model: type = BWMInput) -> str:
    with pytest.raises(ValidationError) as caught:
        model.model_validate(data)
    return "\n".join(error["msg"] for error in caught.value.errors())


def test_valid_input() -> None:
    model = BWMInput.model_validate(valid_input())
    assert model.a_bw == 6
    assert model.best_to("A") == 1
    assert model.to_worst("C") == 1


def test_input_is_frozen() -> None:
    model = BWMInput.model_validate(valid_input())
    with pytest.raises(ValidationError):
        model.best = "B"


def test_from_json() -> None:
    text = (
        '{"criteria": ["A", "B"], "best": "A", "worst": "B",'
        ' "best_to_others": {"B": 3}, "others_to_worst": {"A": 3}}'
    )
    assert BWMInput.model_validate_json(text).a_bw == 3


def test_self_comparisons_may_be_given_as_one() -> None:
    data = valid_input(
        best_to_others={"A": 1, "B": 2, "C": 6}, others_to_worst={"A": 6, "B": 3, "C": 1}
    )
    assert BWMInput.model_validate(data).a_bw == 6


@pytest.mark.parametrize("value", [3.0, 2.5, "3", True])
def test_preferences_must_be_integers(value: object) -> None:
    with pytest.raises(ValidationError):
        BWMInput.model_validate(valid_input(best_to_others={"B": value, "C": 6}))


def test_unknown_fields_are_rejected() -> None:
    assert "Extra inputs are not permitted" in problems(valid_input(comment="x"))


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        (
            {
                "criteria": ["A"],
                "best": "A",
                "worst": "A",
                "best_to_others": {},
                "others_to_worst": {},
            },
            "at least 2 criteria are required",
        ),
        ({"criteria": ["A", "B", "C", " "]}, "must not be empty or blank"),
        ({"criteria": ["A", "B", "C", "B"]}, "duplicate criterion names: ['B']"),
        ({"best": "Z"}, "best criterion 'Z' is not one of the declared"),
        ({"worst": "Z"}, "worst criterion 'Z' is not one of the declared"),
        ({"worst": "A"}, "best and worst criterion must differ"),
        (
            {"best_to_others": {"B": 2, "C": 6, "Z": 2}},
            "best_to_others references unknown criteria: ['Z']",
        ),
        ({"best_to_others": {"C": 6}}, "best_to_others is missing criteria: ['B']"),
        ({"others_to_worst": {"A": 6}}, "others_to_worst is missing criteria: ['B']"),
        ({"best_to_others": {"B": 0, "C": 6}}, "best_to_others['B'] = 0 is outside 1..9"),
        ({"others_to_worst": {"A": 6, "B": 10}}, "others_to_worst['B'] = 10 is outside 1..9"),
        (
            {"best_to_others": {"A": 2, "B": 2, "C": 6}},
            "best_to_others['A'] compares the criterion with itself",
        ),
        (
            {"others_to_worst": {"A": 6, "B": 3, "C": 3}},
            "others_to_worst['C'] compares the criterion with itself",
        ),
        ({"others_to_worst": {"A": 5, "B": 3}}, "inconsistent best-over-worst preference"),
        (
            {"best_to_others": {"B": 7, "C": 6}},
            "best_to_others['B'] = 7 exceeds the best-over-worst preference a_BW = 6",
        ),
        (
            {"others_to_worst": {"A": 6, "B": 8}},
            "others_to_worst['B'] = 8 exceeds the best-over-worst preference a_BW = 6",
        ),
    ],
)
def test_invalid_input(overrides: dict[str, Any], message: str) -> None:
    assert message in problems(valid_input(**overrides))


def test_all_problems_reported_together() -> None:
    data = valid_input(
        criteria=["A", "B", "C", "D"],
        best_to_others={"B": 2, "C": 6, "Z": 1},
        others_to_worst={"A": 5, "B": 3, "D": 2},
    )
    with pytest.raises(ValidationError) as caught:
        BWMInput.model_validate(data)
    found = caught.value.errors()[0]["ctx"]["problems"]
    assert len(found) == 3
    assert any("unknown criteria: ['Z']" in p for p in found)
    assert any("best_to_others is missing criteria: ['D']" in p for p in found)
    assert any("inconsistent best-over-worst" in p for p in found)


def valid_decision(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "criteria": valid_input(),
        "alternatives": ["x", "y"],
        "evaluations": {
            "A": {"type": "scores", "scores": {"x": 0.7, "y": 0.3}},
            "B": {"type": "scores", "scores": {"x": 0.0, "y": 1.0}},
            "C": {
                "type": "comparisons",
                "best": "x",
                "worst": "y",
                "best_to_others": {"y": 4},
                "others_to_worst": {"x": 4},
            },
        },
    }
    return data | overrides


def test_valid_decision() -> None:
    problem = DecisionProblem.model_validate(valid_decision())
    assert problem.evaluations["C"].type == "comparisons"


def test_evaluation_type_is_required() -> None:
    data = valid_decision()
    data["evaluations"]["A"] = {"scores": {"x": 0.7, "y": 0.3}}
    with pytest.raises(ValidationError):
        DecisionProblem.model_validate(data)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.update(alternatives=["x"]), "at least 2 alternatives are required"),
        (lambda d: d.update(alternatives=["x", "y", "x"]), "duplicate alternative names: ['x']"),
        (lambda d: d["evaluations"].pop("B"), "evaluations are missing for criteria: ['B']"),
        (
            lambda d: d["evaluations"].update(Z=d["evaluations"]["A"]),
            "evaluations reference unknown criteria: ['Z']",
        ),
        (
            lambda d: d["evaluations"]["A"]["scores"].pop("y"),
            "evaluations['A']: scores are missing for alternatives: ['y']",
        ),
        (
            lambda d: d["evaluations"]["A"]["scores"].update(z=1),
            "evaluations['A']: scores reference unknown alternatives: ['z']",
        ),
        (
            lambda d: d["evaluations"]["A"]["scores"].update(y=-0.1),
            "evaluations['A']: scores['y'] = -0.1 must be finite and >= 0",
        ),
        (
            lambda d: d["evaluations"]["A"]["scores"].update(y=float("inf")),
            "scores['y'] = inf must be finite",
        ),
        (
            lambda d: d["evaluations"]["C"].update(worst="x"),
            "evaluations['C']: best and worst alternative must differ",
        ),
        (
            lambda d: d["evaluations"]["C"].update(others_to_worst={"x": 3}),
            "evaluations['C']: inconsistent best-over-worst",
        ),
    ],
)
def test_invalid_decision(change, message: str) -> None:
    data = valid_decision()
    change(data)
    assert message in problems(data, DecisionProblem)
