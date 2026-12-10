"""Reproduce the numerical results published in Rezaei (2015)."""

import pytest

from bwm import BWMInput, compute_weights, consistency_index

# Table 5: rows a21 (C2 over worst C1), columns a32 (best C3 over C2), a31 = 8.
# For each a21: (ξ*, w1*, w2*, w3*) for a32 = 1..8, rounded to 2 decimals.
TABLE_5 = {
    1: (
        [1.54, 1.16, 0.85, 0.61, 0.41, 0.24, 0.11, 0.00],
        [0.10] * 8,
        [0.25, 0.22, 0.19, 0.16, 0.14, 0.12, 0.11, 0.10],
        [0.65, 0.68, 0.71, 0.74, 0.76, 0.78, 0.79, 0.80],
    ),
    2: (
        [1.16, 0.70, 0.32, 0.00, 0.26, 0.47, 0.64, 0.78],
        [0.09] * 8,
        [0.29, 0.25, 0.21, 0.18, 0.16, 0.14, 0.12, 0.11],
        [0.62, 0.66, 0.70, 0.73, 0.75, 0.77, 0.79, 0.80],
    ),
    3: (
        [0.85, 0.32, 0.15, 0.54, 0.86, 1.13, 1.35, 1.53],
        [0.08] * 8,
        [0.32, 0.28, 0.24, 0.21, 0.18, 0.16, 0.14, 0.12],
        [0.60, 0.64, 0.68, 0.71, 0.74, 0.76, 0.78, 0.79],
    ),
    4: (
        [0.61, 0.00, 0.54, 1.00, 1.39, 1.73, 2.00, 2.23],
        [0.08] * 8,
        [0.35, 0.31, 0.27, 0.23, 0.20, 0.17, 0.15, 0.14],
        [0.57, 0.62, 0.66, 0.69, 0.72, 0.75, 0.77, 0.79],
    ),
    5: (
        [0.41, 0.26, 0.86, 1.39, 1.86, 2.26, 2.59, 2.88],
        [0.07] * 8,
        [0.39, 0.34, 0.30, 0.26, 0.22, 0.20, 0.17, 0.15],
        [0.54, 0.59, 0.63, 0.67, 0.70, 0.73, 0.76, 0.78],
    ),
    6: (
        [0.24, 0.47, 1.13, 1.73, 2.26, 2.73, 3.13, 3.47],
        [0.07] * 8,
        [0.42, 0.37, 0.32, 0.28, 0.25, 0.22, 0.19, 0.17],
        [0.52, 0.56, 0.61, 0.65, 0.68, 0.72, 0.74, 0.76],
    ),
    7: (
        [0.11, 0.64, 1.35, 2.00, 2.59, 3.13, 3.59, 4.00],
        [0.06] * 8,
        [0.44, 0.40, 0.35, 0.31, 0.28, 0.24, 0.21, 0.19],
        [0.49, 0.54, 0.58, 0.62, 0.66, 0.70, 0.72, 0.75],
    ),
    8: (
        [0.00, 0.78, 1.53, 2.23, 2.88, 3.47, 4.00, 4.47],
        [0.06] * 8,
        [0.47, 0.42, 0.38, 0.34, 0.30, 0.27, 0.24, 0.21],
        [0.47, 0.52, 0.56, 0.60, 0.64, 0.67, 0.71, 0.73],
    ),
}

TABLE_5_CASES = [
    pytest.param(a21, a32, *(column[a32 - 1] for column in TABLE_5[a21]), id=f"a21={a21}-a32={a32}")
    for a21 in TABLE_5
    for a32 in range(1, 9)
]

# Half a unit of the last published digit, plus float noise.
ROUNDED = 0.005 + 1e-9


def test_example_1(example1: BWMInput) -> None:
    result = compute_weights(example1)

    assert result.weights["load flexibility"] == pytest.approx(0.0714, abs=5e-5)
    assert result.weights["accessibility"] == pytest.approx(0.3387, abs=5e-5)
    assert result.weights["cost"] == pytest.approx(0.5899, abs=5e-5)
    assert sum(result.weights.values()) == pytest.approx(1.0)
    assert result.xi == pytest.approx(0.26, abs=0.005)
    assert result.consistency_index == pytest.approx(4.47, abs=0.005)
    assert result.consistency_ratio == pytest.approx(0.058, abs=5e-4)
    assert result.unique


@pytest.mark.parametrize(("a21", "a32", "xi", "w1", "w2", "w3"), TABLE_5_CASES)
def test_table_5(a21: int, a32: int, xi: float, w1: float, w2: float, w3: float) -> None:
    result = compute_weights(
        BWMInput(
            criteria=["C1", "C2", "C3"],
            best="C3",
            worst="C1",
            best_to_others={"C1": 8, "C2": a32},
            others_to_worst={"C2": a21, "C3": 8},
        )
    )

    assert result.xi == pytest.approx(xi, abs=ROUNDED)
    assert result.weights["C1"] == pytest.approx(w1, abs=ROUNDED)
    assert result.weights["C2"] == pytest.approx(w2, abs=ROUNDED)
    assert result.weights["C3"] == pytest.approx(w3, abs=ROUNDED)
    assert result.unique  # n = 3: the optimum is unique


@pytest.mark.parametrize(
    ("a_bw", "expected"),
    [
        (1, 0.00),
        (2, 0.44),
        (3, 1.00),
        (4, 1.63),
        (5, 2.30),
        (6, 3.00),
        (7, 3.73),
        (8, 4.47),
        (9, 5.23),
    ],
)
def test_table_1_consistency_index(a_bw: int, expected: float) -> None:
    assert consistency_index(a_bw) == pytest.approx(expected, abs=ROUNDED)
