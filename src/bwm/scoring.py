"""Overall scores of the alternatives: V_i = Σ_j w_j · p_ij (Rezaei 2015, eq. 2)."""

from typing import Final

from .models import (
    AlternativeComparisons,
    BWMResult,
    DecisionProblem,
    DirectScores,
    RankedAlternative,
    ScoringResult,
)
from .solver import compute_weights

TIE_TOLERANCE: Final = 1e-9
"""Scores closer than this share the same rank."""


def rank(scores: dict[str, float], *, tol: float = TIE_TOLERANCE) -> list[RankedAlternative]:
    """Order by decreasing score; ties share a rank (competition ranking: 1, 2, 2, 4)."""
    ordered = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    ranking: list[RankedAlternative] = []
    for position, (name, score) in enumerate(ordered, start=1):
        if ranking and abs(ranking[-1].score - score) <= tol:
            position = ranking[-1].rank
        ranking.append(RankedAlternative(alternative=name, score=score, rank=position))
    return ranking


def score_alternatives(problem: DecisionProblem, *, tol: float = 1e-9) -> ScoringResult:
    """Weigh the criteria, evaluate the alternatives per criterion, and aggregate."""
    criteria_result = compute_weights(problem.criteria, tol=tol)

    performance: dict[str, dict[str, float]] = {}
    alternative_results: dict[str, BWMResult] = {}
    for criterion in problem.criteria.criteria:
        match problem.evaluations[criterion]:
            case AlternativeComparisons() as comparisons:
                result = compute_weights(comparisons.to_bwm_input(problem.alternatives), tol=tol)
                alternative_results[criterion] = result
                performance[criterion] = result.weights
            case DirectScores(scores=scores):
                performance[criterion] = {a: scores[a] for a in problem.alternatives}

    scores = {
        alternative: sum(
            weight * performance[criterion][alternative]
            for criterion, weight in criteria_result.weights.items()
        )
        for alternative in problem.alternatives
    }
    return ScoringResult(
        scores=scores,
        ranking=rank(scores),
        criteria_result=criteria_result,
        alternative_results=alternative_results,
        performance=performance,
        unique=criteria_result.unique and all(r.unique for r in alternative_results.values()),
    )
