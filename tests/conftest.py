import pytest

from bwm import BWMInput


@pytest.fixture
def example1() -> BWMInput:
    """Rezaei (2015), Example 1: transportation mode selection."""
    return BWMInput(
        criteria=["load flexibility", "accessibility", "cost"],
        best="cost",
        worst="load flexibility",
        best_to_others={"load flexibility": 8, "accessibility": 2},
        others_to_worst={"accessibility": 5, "cost": 8},
    )
