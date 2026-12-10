# Examples: choosing a transportation mode

Both files describe the same decision: a company chooses how to transport its products to a
market. The criteria come from Example 1 of Rezaei (2015). The alternatives and their
evaluations were added for illustration only and are not taken from the paper.

| file | command | what it computes |
|---|---|---|
| [example1.json](example1.json) | `bwm weights` | the criteria weights (steps 1–5 of the BWM) |
| [decision.json](decision.json) | `bwm score` | the criteria weights, then the score and rank of each alternative |

```bash
uv run bwm weights examples/example1.json
uv run bwm score examples/decision.json
```

The numbers below are rounded to 4 decimals. The commands print full precision.

## 1. Criteria weights: `example1.json`

### Steps 1 to 4: the input

1. **Criteria**: `load flexibility`, `accessibility`, `cost`.
2. **Best and worst**: `cost` is the most important criterion (B) and `load flexibility` the least
   important (W).
3. **Best-to-Others** (`best_to_others`), the preference of `cost` over each criterion:

   | | load flexibility | accessibility | cost |
   |---|---|---|---|
   | $a_{Bj}$ | 8 | 2 | 1 (implied) |

4. **Others-to-Worst** (`others_to_worst`), the preference of each criterion over
   `load flexibility`:

   | | load flexibility | accessibility | cost |
   |---|---|---|---|
   | $a_{jW}$ | 1 (implied) | 5 | 8 |

The self-comparisons $a_{BB}$ and $a_{WW}$ are left out of the JSON; they are always $1$. The
best-over-worst preference appears in both vectors (`best_to_others["load flexibility"]` and
`others_to_worst["cost"]`), with the same value, so $a_{BW} = 8$.

### Step 5: the optimisation model

With $w_1, w_2, w_3$ the weights of `load flexibility`, `accessibility` and `cost`, the solver
solves model (6) of the paper:

$$
\begin{aligned}
\min \quad & \xi \\
\text{s.t.} \quad & \left| \frac{w_3}{w_1} - 8 \right| \le \xi, \quad
                    \left| \frac{w_3}{w_2} - 2 \right| \le \xi, \quad
                    \left| \frac{w_2}{w_1} - 5 \right| \le \xi, \\
& w_1 + w_2 + w_3 = 1, \quad w_1, w_2, w_3 \ge 0.
\end{aligned}
$$

The comparisons are not fully consistent. Full consistency would need
$a_{B2} \times a_{2W} = a_{BW}$, but $2 \times 5 = 10 \ne 8$. So no weights satisfy all three
ratios exactly, and $\xi^* > 0$.

### Result

| criterion | weight $w_j^*$ |
|---|---|
| cost | 0.5899 |
| accessibility | 0.3387 |
| load flexibility | 0.0714 |

The weights match the paper. At the optimum, all three ratios are off by the same amount,
$\xi^* \approx 0.2583$:

$$
\frac{w_3^*}{w_1^*} \approx 8.2583, \qquad
\frac{w_3^*}{w_2^*} \approx 1.7417, \qquad
\frac{w_2^*}{w_1^*} \approx 4.7417.
$$

The consistency index for $a_{BW} = 8$ (eq. 8, Table 1) is $CI \approx 4.4689$, so the
consistency ratio is

$$
CR = \frac{\xi^*}{CI} = \frac{0.2583}{4.4689} \approx 0.0578,
$$

close to $0$, i.e. very consistent comparisons. With three criteria the optimum is unique
(`unique: true`), so every interval in `weight_intervals` has (numerically) zero width.

## 2. Scoring alternatives: `decision.json`

The decision file reuses the criteria comparisons above as its `criteria` field. It adds three
alternatives, `truck`, `rail` and `ship`, and one evaluation per criterion. Two kinds of
evaluation are used.

### Direct scores

For `load flexibility` and `accessibility`, the performance $p_{ij}$ of each alternative is given
directly (`"type": "scores"`):

| alternative | load flexibility | accessibility |
|---|---|---|
| truck | 0.5 | 0.6 |
| rail | 0.3 | 0.3 |
| ship | 0.2 | 0.1 |

The scores are already normalised: each column sums to $1$. The library uses direct scores as
given, so normalising them is up to you.

### BWM comparisons of the alternatives

For `cost`, the alternatives are compared with the BWM itself (`"type": "comparisons"`): `ship`
is the cheapest (best), `truck` the most expensive (worst).

| | truck | rail | ship |
|---|---|---|---|
| $a_{\text{ship},j}$ (`best_to_others`) | 4 | 2 | 1 (implied) |
| $a_{j,\text{truck}}$ (`others_to_worst`) | 1 (implied) | 2 | 4 |

These comparisons are fully consistent: $a_{\text{ship},\text{rail}} \times
a_{\text{rail},\text{truck}} = 2 \times 2 = 4 = a_{\text{ship},\text{truck}}$. The solver
therefore finds $\xi^* = 0$ and the exact weights

$$
p_{\text{ship}} = \tfrac{4}{7} \approx 0.5714, \qquad
p_{\text{rail}} = \tfrac{2}{7} \approx 0.2857, \qquad
p_{\text{truck}} = \tfrac{1}{7} \approx 0.1429.
$$

They are reported under `alternative_results["cost"]`.

### Aggregation

The overall score of each alternative is the weighted sum (eq. 2):

$$
V_i = \sum_{j=1}^{n} w_j \, p_{ij}
$$

Each criterion contributes $w_j \, p_{ij}$:

| alternative | load flexibility | accessibility | cost | $V_i$ | rank |
|---|---|---|---|---|---|
| ship | 0.0143 | 0.0339 | 0.3371 | **0.3852** | 1 |
| truck | 0.0357 | 0.2032 | 0.0843 | **0.3232** | 2 |
| rail | 0.0214 | 0.1016 | 0.1685 | **0.2916** | 3 |

`ship` wins because it is clearly the best on `cost`, which weighs almost $0.59$. `truck` leads on
the two other criteria but cannot make up the gap. Since every $p_{ij}$ column sums to $1$, the
scores also sum to $1$. Every weight vector involved is unique, so the result reports
`unique: true`.

## Trying variations

- Make the criteria comparisons fully consistent, e.g. `best_to_others["accessibility"] = 2` with
  `others_to_worst["accessibility"] = 4`. Then $2 \times 4 = 8 = a_{BW}$ and the output shows
  `xi` $= 0$.
- Break a validation rule, e.g. set `others_to_worst["cost"]` to `7`. `bwm weights` exits with
  code 1 and lists the problem: the two statements of $a_{BW}$ disagree.
- Raise the `truck` score on `accessibility`, or give `cost` less weight, and see the ranking
  change.
