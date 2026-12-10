"""Consistency index and ratio of the BWM (Rezaei 2015, section 2.2)."""

import math


def consistency_index(a_bw: int) -> float:
    """Maximum possible ξ for a given best-over-worst preference a_BW.

    It is the relevant root of eq. (8): ξ² - (1 + 2·a_BW)·ξ + (a_BW² - a_BW) = 0,
    i.e. ((1 + 2a) - √(1 + 8a)) / 2. It reproduces Table 1 (e.g. 4.47 for a_BW = 8).
    """
    if a_bw < 1:
        raise ValueError(f"a_BW must be >= 1, got {a_bw}")
    return ((1 + 2 * a_bw) - math.sqrt(1 + 8 * a_bw)) / 2


def consistency_ratio(xi: float, a_bw: int) -> float:
    """Consistency ratio ξ* / CI (eq. 9); 0 when a_BW = 1 (all elements equal)."""
    index = consistency_index(a_bw)
    return 0.0 if index == 0 else xi / index
