"""Step 5 of the BWM: optimal weights of model (6) (Rezaei 2015).

Model (6) minimises ξ subject to |w_B/w_j - a_Bj| ≤ ξ and |w_j/w_W - a_jW| ≤ ξ for all j,
Σ w_j = 1, w_j ≥ 0. It is non-convex, but for a *fixed* ξ every constraint is linear,
since (for w_j > 0)

    |w_B/w_j - a| ≤ ξ   ⟺   (a - ξ)·w_j ≤ w_B ≤ (a + ξ)·w_j.

Feasibility is monotone in ξ, so the global optimum ξ* is found exactly by bisection
on ξ with a linear feasibility problem at each step. The weights are then taken from
the feasible set at ξ*; when that set is not a single point (possible for n > 3), the
range of every weight over it is reported as well.
"""

from typing import Final

import numpy as np
from scipy.optimize import linprog

from .consistency import consistency_index, consistency_ratio
from .models import BWMInput, BWMResult, WeightInterval

MIN_WEIGHT: Final = 1e-12
"""Lower bound of every weight, so that all ratios w_i/w_j stay finite."""

EVALUATION_SLACK: Final = 1e-8
"""Added to the bisection's ξ* when extracting the weights and their intervals: exactly
at ξ* the feasible set degenerates and objective LPs may wrongly report infeasibility."""

UNIQUENESS_TOLERANCE: Final = 1e-6
"""Maximum interval width for the optimal weights to be reported as unique."""


class SolverError(RuntimeError):
    """The LP solver failed for a reason other than infeasibility."""


class _FeasibilityModel:
    """Linear constraints of model (6) for a given ξ."""

    def __init__(self, problem: BWMInput) -> None:
        self.names = list(problem.criteria)
        self.n = len(self.names)
        index = {name: i for i, name in enumerate(self.names)}
        b, w = index[problem.best], index[problem.worst]
        # Each pair (numerator, denominator, a) stands for |w_num/w_den - a| ≤ ξ.
        self.pairs = [(b, index[j], problem.best_to(j)) for j in self.names if j != problem.best]
        self.pairs += [(index[j], w, problem.to_worst(j)) for j in self.names if j != problem.worst]
        self.a_eq = np.ones((1, self.n))
        self.b_eq = np.ones(1)
        self.bounds = [(MIN_WEIGHT, None)] * self.n

    def constraints(self, xi: float) -> tuple[np.ndarray, np.ndarray]:
        rows = np.zeros((2 * len(self.pairs), self.n))
        for k, (num, den, a) in enumerate(self.pairs):
            # w_num - (a + ξ)·w_den ≤ 0
            rows[2 * k, num] += 1
            rows[2 * k, den] -= a + xi
            # (a - ξ)·w_den - w_num ≤ 0
            rows[2 * k + 1, num] -= 1
            rows[2 * k + 1, den] += a - xi
        return rows, np.zeros(len(rows))

    def solve(self, xi: float, objective: np.ndarray):
        """Minimise ``objective`` over the feasible weights at ξ."""
        a_ub, b_ub = self.constraints(xi)
        result = linprog(
            objective,
            A_ub=a_ub,
            b_ub=b_ub,
            A_eq=self.a_eq,
            b_eq=self.b_eq,
            bounds=self.bounds,
            method="highs",
        )
        if result.status not in (0, 2):  # 0: optimal, 2: infeasible
            raise SolverError(f"linprog failed at ξ={xi}: {result.message}")
        return result

    def margin(self, xi: float) -> tuple[float, np.ndarray]:
        """Smallest s such that every constraint at ξ holds within s, and its weights.

        This LP is always feasible, and ξ is feasible exactly when the margin is <= 0.
        Deciding feasibility through it avoids relying on the LP solver's feasibility
        tolerance, which would otherwise accept values of ξ slightly below ξ*.
        """
        a_ub, b_ub = self.constraints(xi)
        a_ub = np.hstack([a_ub, -np.ones((len(a_ub), 1))])
        c = np.zeros(self.n + 1)
        c[-1] = 1.0
        result = linprog(
            c,
            A_ub=a_ub,
            b_ub=b_ub,
            A_eq=np.hstack([self.a_eq, np.zeros((1, 1))]),
            b_eq=self.b_eq,
            bounds=[*self.bounds, (None, None)],
            method="highs",
        )
        if result.status != 0:
            raise SolverError(f"margin LP failed at ξ={xi}: {result.message}")
        return float(result.fun), result.x[: self.n]

    def is_feasible(self, xi: float) -> bool:
        return self.margin(xi)[0] <= 0

    def max_deviation(self, weights: np.ndarray) -> float:
        """The objective of model (5) for the given weights."""
        return max(abs(weights[num] / weights[den] - a) for num, den, a in self.pairs)


def compute_weights(problem: BWMInput, *, tol: float = 1e-9) -> BWMResult:
    """Determine the optimal weights of a validated BWM input (step 5).

    ``tol`` is the width of the final bisection interval on ξ. The returned ``xi`` is
    the objective actually achieved by the returned weights.
    """
    if tol <= 0:
        raise ValueError(f"tol must be > 0, got {tol}")
    model = _FeasibilityModel(problem)
    a_bw = problem.a_bw

    # ξ = a_BW - 1 is always feasible: equal weights give |1 - a| = a - 1 ≤ a_BW - 1.
    low, high = 0.0, float(a_bw - 1)
    if model.is_feasible(low):
        high = low
    while high - low > tol:
        middle = (low + high) / 2
        if model.is_feasible(middle):
            high = middle
        else:
            low = middle

    # The margin LP's minimiser satisfies every constraint at ξ = high.
    weights = model.margin(high)[1]
    weights = weights / weights.sum()

    evaluation_xi = high + EVALUATION_SLACK

    def optimum(objective: np.ndarray):
        result = model.solve(evaluation_xi, objective)
        if result.status != 0:
            raise SolverError(f"no feasible weights at ξ={evaluation_xi}: {result.message}")
        return result

    intervals: dict[str, WeightInterval] = {}
    for i, name in enumerate(model.names):
        unit = np.zeros(model.n)
        unit[i] = 1.0
        lower = optimum(unit).fun
        upper = -optimum(-unit).fun
        intervals[name] = WeightInterval(lower=float(lower), upper=float(upper))

    xi = model.max_deviation(weights)
    return BWMResult(
        weights={name: float(w) for name, w in zip(model.names, weights, strict=True)},
        xi=xi,
        consistency_index=consistency_index(a_bw),
        consistency_ratio=consistency_ratio(xi, a_bw),
        weight_intervals=intervals,
        unique=all(iv.upper - iv.lower <= UNIQUENESS_TOLERANCE for iv in intervals.values()),
    )
