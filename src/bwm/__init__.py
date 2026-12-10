"""Best-Worst Method (BWM) for multi-criteria decision making (Rezaei, 2015)."""

from .consistency import consistency_index, consistency_ratio
from .models import (
    AlternativeComparisons,
    BWMInput,
    BWMResult,
    DecisionProblem,
    DirectScores,
    RankedAlternative,
    ScoringResult,
    WeightInterval,
)
from .scoring import score_alternatives
from .solver import SolverError, compute_weights

__all__ = [
    "AlternativeComparisons",
    "BWMInput",
    "BWMResult",
    "DecisionProblem",
    "DirectScores",
    "RankedAlternative",
    "ScoringResult",
    "SolverError",
    "WeightInterval",
    "compute_weights",
    "consistency_index",
    "consistency_ratio",
    "main",
    "score_alternatives",
]


def main() -> None:
    from .cli import cli

    cli(prog_name="bwm")
