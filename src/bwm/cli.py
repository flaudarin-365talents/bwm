"""Command line interface: JSON in, JSON out.

Exit codes: 0 success, 1 invalid problem content, 2 usage error (missing file, bad JSON).
"""

import json
from pathlib import Path

import click
from pydantic import BaseModel, ValidationError

from .models import BWMInput, DecisionProblem
from .scoring import score_alternatives
from .solver import compute_weights


def _load[M: BaseModel](path: Path, model: type[M]) -> M:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise click.BadParameter(f"invalid JSON in {path}: {error}", param_hint="FILE") from error
    try:
        return model.model_validate(data)
    except ValidationError as error:
        click.echo(f"Invalid input in {path}:", err=True)
        for issue in error.errors():
            location = ".".join(str(part) for part in issue["loc"]) or "<root>"
            click.echo(f"{location}:", err=True)
            for line in issue["msg"].splitlines():
                click.echo(f"  {line}", err=True)
        raise SystemExit(1) from None


def _emit(result: BaseModel) -> None:
    click.echo(result.model_dump_json(indent=2))


_FILE = click.Path(exists=True, dir_okay=False, path_type=Path)


@click.group()
@click.version_option(package_name="bwm")
def cli() -> None:
    """Best-Worst Method (Rezaei, 2015) for multi-criteria decision making."""


@cli.command()
@click.argument("file", type=_FILE)
def weights(file: Path) -> None:
    """Compute the optimal criteria weights of a BWM problem stored in FILE."""
    _emit(compute_weights(_load(file, BWMInput)))


@cli.command()
@click.argument("file", type=_FILE)
def score(file: Path) -> None:
    """Weigh the criteria and score the alternatives of the decision stored in FILE."""
    _emit(score_alternatives(_load(file, DecisionProblem)))
