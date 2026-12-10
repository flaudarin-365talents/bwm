import json
from pathlib import Path

from click.testing import CliRunner

from bwm.cli import cli

EXAMPLE_1 = {
    "criteria": ["C1", "C2", "C3"],
    "best": "C3",
    "worst": "C1",
    "best_to_others": {"C1": 8, "C2": 2},
    "others_to_worst": {"C2": 5, "C3": 8},
}


def run(*args: str):
    return CliRunner().invoke(cli, list(args))


def write(tmp_path: Path, data: object, name: str = "problem.json") -> str:
    path = tmp_path / name
    path.write_text(data if isinstance(data, str) else json.dumps(data))
    return str(path)


def test_weights(tmp_path: Path) -> None:
    result = run("weights", write(tmp_path, EXAMPLE_1))
    assert result.exit_code == 0, result.output
    output = json.loads(result.stdout)
    assert round(output["weights"]["C2"], 4) == 0.3387
    assert output["unique"] is True


def test_score(tmp_path: Path) -> None:
    decision = {
        "criteria": EXAMPLE_1,
        "alternatives": ["x", "y"],
        "evaluations": {
            c: {"type": "scores", "scores": {"x": 0.6, "y": 0.4}} for c in ["C1", "C2", "C3"]
        },
    }
    result = run("score", write(tmp_path, decision))
    assert result.exit_code == 0, result.output
    output = json.loads(result.stdout)
    assert output["ranking"][0]["alternative"] == "x"
    assert output["ranking"][0]["rank"] == 1
    assert abs(output["scores"]["x"] - 0.6) < 1e-9


def test_invalid_content_exits_1(tmp_path: Path) -> None:
    result = run("weights", write(tmp_path, EXAMPLE_1 | {"worst": "C3"}))
    assert result.exit_code == 1
    assert "best and worst criterion must differ" in result.stderr
    assert result.stdout == ""


def test_malformed_json_exits_2(tmp_path: Path) -> None:
    result = run("weights", write(tmp_path, "{not json"))
    assert result.exit_code == 2
    assert "invalid JSON" in result.stderr


def test_missing_file_exits_2(tmp_path: Path) -> None:
    result = run("weights", str(tmp_path / "absent.json"))
    assert result.exit_code == 2
