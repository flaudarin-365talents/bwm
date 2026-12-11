# bwm — Best-Worst Method

A Python implementation of the **Best-Worst Method** (BWM) for multi-criteria decision making:

> J. Rezaei, *Best-worst multi-criteria decision-making method*, Omega 53 (2015) 49–57.
> <https://doi.org/10.1016/j.omega.2014.11.009>

The decision-maker carries out steps 1–4 and describes them in an input structure:

1. the set of decision criteria;
2. the best (most important) and the worst (least important) criterion;
3. the preference of the best criterion over every other one, $a_{Bj} \in \{1, \dots, 9\}$
   (*Best-to-Others*);
4. the preference of every criterion over the worst one, $a_{jW} \in \{1, \dots, 9\}$
   (*Others-to-Worst*).

Step 5 validates that input and computes the **optimal weights** by solving the paper's
model (6):

$$
\begin{aligned}
\min_{w,\,\xi} \quad & \xi \\
\text{s.t.} \quad & \left| \frac{w_B}{w_j} - a_{Bj} \right| \le \xi \quad \forall j \\
& \left| \frac{w_j}{w_W} - a_{jW} \right| \le \xi \quad \forall j \\
& \sum_j w_j = 1, \qquad w_j \ge 0 \quad \forall j
\end{aligned}
$$

The model is non-convex, but for a fixed $\xi$ every constraint is linear. For instance:

$$
\left| \frac{w_B}{w_j} - a_{Bj} \right| \le \xi
\iff
(a_{Bj} - \xi)\, w_j \le w_B \le (a_{Bj} + \xi)\, w_j
\qquad (w_j > 0)
$$

The solver therefore finds the **exact global optimum** by bisection on $\xi$, using a
`scipy.optimize.linprog` (HiGHS) problem at each step. It reproduces Example 1 and all 64 cases
of Table 5 of the paper.

The package can also score alternatives (eq. 2), where $p_{ij}$ is the performance of
alternative $i$ on criterion $j$:

$$
V_i = \sum_{j=1}^{n} w_j \, p_{ij}
$$

## Installation

Requires Python 3.14 or later. The package is not on PyPI (the name `bwm` is already taken
there); install it from this Git repository or from a local checkout.

### As a dependency of another project

Install a tagged release from GitHub (recommended). Pinning a tag keeps builds reproducible:

```bash
uv add "bwm @ git+https://github.com/flaudarin-365talents/decision-making@v0.1.0"
```

This adds the following to the project's `pyproject.toml`, and `uv.lock` records the exact
commit. To upgrade, change the tag and run `uv lock`.

```toml
[project]
dependencies = ["bwm"]

[tool.uv.sources]
bwm = { git = "https://github.com/flaudarin-365talents/decision-making", tag = "v0.1.0" }
```

With pip:

```bash
pip install "bwm @ git+https://github.com/flaudarin-365talents/decision-making@v0.1.0"
```

While working on `bwm` and another project at the same time, install a local checkout in
editable mode, so changes to `bwm` take effect immediately. The path only exists on your
machine, so do not commit this setup:

```bash
uv add --editable ../bwm
```

If several projects in the same directory use `bwm`, you can instead declare a
[uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/) and depend on it with
`bwm = { workspace = true }` under `[tool.uv.sources]`.

Then import it as usual:

```python
from bwm import BWMInput, compute_weights, score_alternatives
```

The package ships a `py.typed` marker, so type checkers use its annotations. Installing it also
provides the `bwm` command-line tool.

### For development

Clone the repository and install with [uv](https://docs.astral.sh/uv/):

```bash
uv sync            # runtime + dev dependencies
uv run bwm --help
```

## Input format

### Criteria comparisons (`bwm weights`)

```json
{
  "criteria": ["load flexibility", "accessibility", "cost"],
  "best": "cost",
  "worst": "load flexibility",
  "best_to_others": {"load flexibility": 8, "accessibility": 2},
  "others_to_worst": {"accessibility": 5, "cost": 8}
}
```

Validation rules:

- At least 2 criteria, with unique, non-blank names. Best and worst must differ.
- Both vectors cover exactly the declared criteria. The self-comparisons $a_{BB}$ and $a_{WW}$
  may be left out; if given, they must be `1`.
- Every preference is an **integer** between 1 and 9 (`3.0`, `"3"` or `true` are rejected).
- The best-over-worst preference appears in both vectors (`best_to_others[worst]` and
  `others_to_worst[best]`), and both values must be equal: this is $a_{BW}$.
- Every preference must be $\le a_{BW}$. A larger value would make some criterion worse than the
  worst or better than the best.
- Ties are allowed (e.g. $a_{Bj} = 1$ for a criterion as important as the best).

Every problem is reported at once in a single `pydantic.ValidationError`.

### Decision problem (`bwm score`)

The criteria comparisons, the alternatives, and one evaluation per criterion. Each evaluation is
either BWM comparisons of the alternatives or direct scores:

```json
{
  "criteria": { "...": "criteria comparisons, as above" },
  "alternatives": ["truck", "rail", "ship"],
  "evaluations": {
    "load flexibility": {"type": "scores", "scores": {"truck": 0.5, "rail": 0.3, "ship": 0.2}},
    "accessibility":    {"type": "scores", "scores": {"truck": 0.6, "rail": 0.3, "ship": 0.1}},
    "cost": {
      "type": "comparisons",
      "best": "ship",
      "worst": "truck",
      "best_to_others": {"rail": 2, "truck": 4},
      "others_to_worst": {"rail": 2, "ship": 4}
    }
  }
}
```

Comparisons follow the same rules as the criteria comparisons. Direct scores must be finite and
≥ 0, and are **used as given**: there is no normalisation and no cost/benefit inversion.
Normalise them yourself (for instance so that each criterion's scores sum to 1, as
comparison-derived weights do). Otherwise a criterion measured in large units dominates the
total score.

Complete files are available in [examples/](examples/).

## Python API

```python
from bwm import BWMInput, DecisionProblem, compute_weights, score_alternatives

problem = BWMInput(
    criteria=["load flexibility", "accessibility", "cost"],
    best="cost",
    worst="load flexibility",
    best_to_others={"load flexibility": 8, "accessibility": 2},
    others_to_worst={"accessibility": 5, "cost": 8},
)
result = compute_weights(problem)
result.weights  # {'load flexibility': 0.0714, 'accessibility': 0.3387, 'cost': 0.5899}
result.xi  # 0.2583  (ξ*)
result.consistency_index  # 4.4689  (CI for a_BW = 8, eq. 8)
result.consistency_ratio  # 0.0578  (ξ* / CI, eq. 9)
result.unique  # True

decision = DecisionProblem.model_validate_json(open("examples/decision.json").read())
scoring = score_alternatives(decision)
scoring.ranking  # ship (0.385) > truck (0.323) > rail (0.292)
```

Inputs and results are frozen pydantic models: `BWMInput.model_validate_json(...)` parses JSON,
and `result.model_dump_json()` serialises a result.

### Results

`BWMResult`:

| field | meaning |
|---|---|
| `weights` | optimal weights (sum to 1) |
| `xi` | $\xi^*$, the largest deviation achieved by these weights |
| `consistency_index` | maximum possible $\xi$ for this $a_{BW}$ (eq. 8, matches Table 1) |
| `consistency_ratio` | $\xi^* / CI$, 0 = fully consistent. Reported only: no threshold is applied |
| `weight_intervals` | $[w_j^{\min}, w_j^{\max}]$ of every weight over **all** optimal solutions |
| `unique` | `True` when every interval is narrower than $10^{-6}$ |

The consistency index is the relevant root of eq. (8),
$\xi^2 - (1 + 2a_{BW})\,\xi + (a_{BW}^2 - a_{BW}) = 0$, and the consistency ratio follows eq. (9):

$$
CI = \frac{(1 + 2a_{BW}) - \sqrt{1 + 8a_{BW}}}{2},
\qquad
CR = \frac{\xi^*}{CI} \quad (CR = 0 \text{ when } a_{BW} = 1)
$$

For more than 3 criteria, several weight vectors can be optimal (see the paper, after Example 1).
`weights` is one of them, and `weight_intervals` shows how far each weight can move.

`ScoringResult` holds `scores` ($V_i$), `ranking` (decreasing score; ties within $10^{-9}$ share
a rank, e.g. 1, 2, 2, 4), `criteria_result`, `alternative_results` (for comparison-based
criteria), `performance` (the $p_{ij}$ that were used) and `unique` (whether every weight vector
involved is unique). Scores are computed from the point solutions.

## Command line

```bash
uv run bwm weights examples/example1.json   # criteria weights as JSON
uv run bwm score examples/decision.json     # scores and ranking as JSON
```

The result is printed to stdout as JSON. Exit codes:

- `0`: success.
- `1`: invalid content; every problem is listed on stderr.
- `2`: usage error (missing file, malformed JSON).

## Development

```bash
uv run pytest                       # includes Example 1, Table 1 and all 64 cases of Table 5
uv run pre-commit install           # once: run the checks below on every commit
uv run pre-commit run --all-files   # ruff check --fix, ruff format, JSON/YAML/AST/whitespace checks
```

The hooks are configured in `.pre-commit-config.yaml` and the ruff rules in `pyproject.toml`.
Keep the ruff `rev` of the pre-commit hook in step with the `ruff` version of the dev group.
