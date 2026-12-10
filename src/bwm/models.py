"""Input and result models for the Best-Worst Method (Rezaei, 2015).

Field-level problems (wrong JSON types, non-integer preferences, ...) are reported by
pydantic itself. All semantic checks (membership, ranges, a_BW agreement, ...) are
collected by a single after-validator and reported together, so that a user can fix
every problem of an input in one pass.
"""

import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator
from pydantic_core import PydanticCustomError

MIN_PREFERENCE = 1
MAX_PREFERENCE = 9

_PLURAL = {"criterion": "criteria", "alternative": "alternatives"}


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


def _raise_if_problems(problems: list[str]) -> None:
    if problems:
        raise PydanticCustomError(
            "bwm_invalid_input",
            "{details}",
            {"details": "\n".join(f"- {p}" for p in problems), "problems": problems},
        )


def _check_elements(elements: list[str], label: str) -> list[str]:
    """Check the set of compared elements (criteria or alternatives)."""
    problems: list[str] = []
    if len(elements) < 2:
        problems.append(f"at least 2 {_PLURAL[label]} are required, got {len(elements)}")
    for name in elements:
        if not name.strip():
            problems.append(f"{label} names must not be empty or blank: {name!r}")
    duplicates = sorted({name for name in elements if elements.count(name) > 1})
    if duplicates:
        problems.append(f"duplicate {label} names: {duplicates}")
    return problems


def _check_comparisons(
    elements: list[str],
    best: str,
    worst: str,
    best_to_others: dict[str, int],
    others_to_worst: dict[str, int],
    label: str,
) -> list[str]:
    """Check BWM steps 2-4 against the set of elements of step 1.

    Returns the list of every problem found (empty when the comparisons are valid).
    """
    problems: list[str] = []
    known = set(elements)

    if best not in known:
        problems.append(f"best {label} {best!r} is not one of the declared {_PLURAL[label]}")
    if worst not in known:
        problems.append(f"worst {label} {worst!r} is not one of the declared {_PLURAL[label]}")
    if best == worst:
        problems.append(f"best and worst {label} must differ, both are {best!r}")

    vectors = (
        ("best_to_others", best_to_others, best),
        ("others_to_worst", others_to_worst, worst),
    )
    for vector_name, vector, self_element in vectors:
        extra = sorted(set(vector) - known)
        if extra:
            problems.append(f"{vector_name} references unknown {_PLURAL[label]}: {extra}")
        missing = [e for e in elements if e not in vector and e != self_element]
        if missing:
            problems.append(f"{vector_name} is missing {_PLURAL[label]}: {missing}")
        for name, value in vector.items():
            if not MIN_PREFERENCE <= value <= MAX_PREFERENCE:
                problems.append(
                    f"{vector_name}[{name!r}] = {value} is outside "
                    f"{MIN_PREFERENCE}..{MAX_PREFERENCE}"
                )
        if self_element in vector and vector[self_element] != 1:
            problems.append(
                f"{vector_name}[{self_element!r}] compares the {label} with itself "
                f"and must be 1, got {vector[self_element]}"
            )

    # a_BW is stated twice: best_to_others[worst] and others_to_worst[best].
    a_bw = best_to_others.get(worst)
    a_bw_again = others_to_worst.get(best)
    if best != worst and a_bw is not None and a_bw_again is not None:
        if a_bw != a_bw_again:
            problems.append(
                f"inconsistent best-over-worst preference: best_to_others[{worst!r}] = "
                f"{a_bw} but others_to_worst[{best!r}] = {a_bw_again}"
            )
        elif MIN_PREFERENCE <= a_bw <= MAX_PREFERENCE:
            # Every comparison must lie in 1..a_BW (Rezaei 2015, section 2.2).
            for vector_name, vector, _ in vectors:
                for name, value in vector.items():
                    if a_bw < value <= MAX_PREFERENCE:
                        problems.append(
                            f"{vector_name}[{name!r}] = {value} exceeds the best-over-worst "
                            f"preference a_BW = {a_bw}"
                        )
    return problems


class BWMInput(_Frozen):
    """Steps 1-4 of the BWM: the elements, the best and worst one, and both vectors.

    ``best_to_others[j]`` is a_Bj, the preference of the best element over j.
    ``others_to_worst[j]`` is a_jW, the preference of j over the worst element.
    The self-comparisons a_BB and a_WW may be omitted; if given they must be 1.
    """

    criteria: list[str] = Field(description="Step 1: the decision criteria.")
    best: str = Field(description="Step 2: the best (most important) criterion.")
    worst: str = Field(description="Step 2: the worst (least important) criterion.")
    best_to_others: dict[str, StrictInt] = Field(description="Step 3: a_Bj for every j.")
    others_to_worst: dict[str, StrictInt] = Field(description="Step 4: a_jW for every j.")

    @model_validator(mode="after")
    def _validate(self) -> BWMInput:
        problems = _check_elements(self.criteria, "criterion")
        problems += _check_comparisons(
            self.criteria,
            self.best,
            self.worst,
            self.best_to_others,
            self.others_to_worst,
            "criterion",
        )
        _raise_if_problems(problems)
        return self

    @property
    def a_bw(self) -> int:
        """The preference of the best criterion over the worst one."""
        return self.best_to_others[self.worst]

    def best_to(self, name: str) -> int:
        return 1 if name == self.best else self.best_to_others[name]

    def to_worst(self, name: str) -> int:
        return 1 if name == self.worst else self.others_to_worst[name]


class AlternativeComparisons(_Frozen):
    """BWM comparisons of the alternatives with respect to one criterion."""

    type: Literal["comparisons"]
    best: str
    worst: str
    best_to_others: dict[str, StrictInt]
    others_to_worst: dict[str, StrictInt]

    def to_bwm_input(self, alternatives: list[str]) -> BWMInput:
        return BWMInput(
            criteria=alternatives,
            best=self.best,
            worst=self.worst,
            best_to_others=self.best_to_others,
            others_to_worst=self.others_to_worst,
        )


class DirectScores(_Frozen):
    """Scores p_ij given directly for one criterion.

    They are used as given: no normalisation and no direction (cost/benefit) handling.
    """

    type: Literal["scores"]
    scores: dict[str, float]


Evaluation = Annotated[AlternativeComparisons | DirectScores, Field(discriminator="type")]


class DecisionProblem(_Frozen):
    """Criteria comparisons plus the evaluation of every alternative per criterion."""

    criteria: BWMInput
    alternatives: list[str]
    evaluations: dict[str, Evaluation]

    @model_validator(mode="after")
    def _validate(self) -> DecisionProblem:
        problems = _check_elements(self.alternatives, "alternative")
        known_alternatives = set(self.alternatives)
        criteria = self.criteria.criteria

        unknown = sorted(set(self.evaluations) - set(criteria))
        if unknown:
            problems.append(f"evaluations reference unknown criteria: {unknown}")
        missing = [c for c in criteria if c not in self.evaluations]
        if missing:
            problems.append(f"evaluations are missing for criteria: {missing}")

        for criterion, evaluation in self.evaluations.items():
            prefix = f"evaluations[{criterion!r}]: "
            match evaluation:
                case AlternativeComparisons():
                    sub = _check_comparisons(
                        self.alternatives,
                        evaluation.best,
                        evaluation.worst,
                        evaluation.best_to_others,
                        evaluation.others_to_worst,
                        "alternative",
                    )
                case DirectScores():
                    sub = []
                    extra = sorted(set(evaluation.scores) - known_alternatives)
                    if extra:
                        sub.append(f"scores reference unknown alternatives: {extra}")
                    absent = [a for a in self.alternatives if a not in evaluation.scores]
                    if absent:
                        sub.append(f"scores are missing for alternatives: {absent}")
                    for name, value in evaluation.scores.items():
                        if not math.isfinite(value) or value < 0:
                            sub.append(f"scores[{name!r}] = {value} must be finite and >= 0")
            problems += [prefix + p for p in sub]

        _raise_if_problems(problems)
        return self


class WeightInterval(_Frozen):
    """Range of a weight over all optimal solutions of model (6)."""

    lower: float
    upper: float


class BWMResult(_Frozen):
    """Step 5 output: optimal weights and their reliability."""

    weights: dict[str, float]
    xi: float = Field(description="Optimal objective ξ* of model (6).")
    consistency_index: float
    consistency_ratio: float
    weight_intervals: dict[str, WeightInterval]
    unique: bool = Field(description="True when the optimal weight vector is unique.")


class RankedAlternative(_Frozen):
    alternative: str
    score: float
    rank: int


class ScoringResult(_Frozen):
    """Overall scores V_i = Σ_j w_j p_ij of the alternatives."""

    scores: dict[str, float]
    ranking: list[RankedAlternative]
    criteria_result: BWMResult
    alternative_results: dict[str, BWMResult] = Field(
        description="BWM results of the criteria evaluated through comparisons."
    )
    performance: dict[str, dict[str, float]] = Field(
        description="p_ij used for scoring, keyed by criterion then alternative."
    )
    unique: bool = Field(description="True when every weight vector involved is unique.")
