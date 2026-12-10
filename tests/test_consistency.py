import pytest

from bwm import consistency_index, consistency_ratio


def test_index_solves_equation_8() -> None:
    for a in range(1, 10):
        xi = consistency_index(a)
        assert xi**2 - (1 + 2 * a) * xi + (a**2 - a) == pytest.approx(0, abs=1e-9)
        assert 0 <= xi <= a


def test_ratio() -> None:
    assert consistency_ratio(0.0, 8) == 0.0
    assert consistency_ratio(consistency_index(8), 8) == pytest.approx(1.0)


def test_ratio_is_zero_when_all_equal() -> None:
    assert consistency_ratio(0.0, 1) == 0.0


def test_index_rejects_invalid_a_bw() -> None:
    with pytest.raises(ValueError):
        consistency_index(0)
