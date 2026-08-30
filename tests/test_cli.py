import json
from pathlib import Path

from matrixbeacon.cli import main

ROOT = Path(__file__).parents[1]


def test_cli_clean_workflow_exits_zero(capsys) -> None:
    assert main(["audit", str(ROOT / "examples" / "healthy.yml")]) == 0
    assert "No findings" in capsys.readouterr().out


def test_cli_risky_workflow_exits_one_and_writes_json(tmp_path: Path) -> None:
    output = tmp_path / "report.json"

    assert (
        main(
            [
                "audit",
                str(ROOT / "examples" / "risky.yml"),
                "--format",
                "json",
                "--output",
                str(output),
            ]
        )
        == 1
    )
    assert json.loads(output.read_text(encoding="utf-8"))["findings"]


def test_cli_bad_input_exits_two(capsys) -> None:
    assert main(["audit", str(ROOT / "examples" / "malformed.yml")]) == 2
    assert "MatrixBeacon error" in capsys.readouterr().err
