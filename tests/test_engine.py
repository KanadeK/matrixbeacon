from pathlib import Path

import pytest

from matrixbeacon.engine import MatrixBeaconInputError, audit, exit_status, severity

ROOT = Path(__file__).parents[1]


def test_healthy_matrix_applies_include_and_exclude() -> None:
    report = audit(ROOT / "examples" / "healthy.yml")
    job = report.jobs[0]

    assert len(job.combinations) == 3
    assert {item["os"] for item in job.combinations} == {"ubuntu-latest", "windows-latest"}
    assert job.parallel_waves == 2
    assert not report.findings
    assert exit_status(report) == 0


def test_risky_matrix_reports_duplicates_unmatched_rules_and_dynamic_jobs() -> None:
    report = audit(ROOT / "examples" / "risky.yml")
    static = next(job for job in report.jobs if job.job_id == "static")
    generated = next(job for job in report.jobs if job.job_id == "generated")

    assert len(static.combinations) == 3
    assert {item.code for item in static.findings} == {"MB002", "MB005", "MB006"}
    assert generated.dynamic is True
    assert any(item.code == "MB007" for item in generated.findings)
    assert exit_status(report) == 1


def test_empty_dimension_is_blocking() -> None:
    path = ROOT / "tests" / "fixtures" / "empty.yml"
    report = audit(path)

    assert any(item.code == "MB001" for item in report.findings)
    assert exit_status(report) == 1


def test_missing_jobs_is_a_valid_empty_report(tmp_path: Path) -> None:
    path = tmp_path / "workflow.yml"
    path.write_text("name: no jobs\n", encoding="utf-8")

    report = audit(path)

    assert report.jobs == []
    assert report.findings == []


def test_invalid_workflow_raises_input_error() -> None:
    with pytest.raises(MatrixBeaconInputError):
        audit(ROOT / "examples" / "malformed.yml")


def test_diagnostic_paths_and_parallel_validation(tmp_path: Path) -> None:
    path = tmp_path / "diagnostics.yml"
    path.write_text(
        """jobs:
  invalid-shapes:
    strategy:
      max-parallel: nope
      matrix:
        value: scalar
        include: scalar
        exclude: scalar
  invalid-items:
    strategy:
      max-parallel: 0
      matrix:
        value: [one]
        include: [bad]
        exclude: [bad, {value: missing}]
  dynamic-dimension:
    strategy:
      matrix:
        value: ${{ inputs.values }}
  dynamic-include:
    strategy:
      matrix:
        value: [one]
        include: ${{ inputs.include }}
  dynamic-exclude:
    strategy:
      matrix:
        value: [one]
        exclude: ${{ inputs.exclude }}
  fully-excluded:
    strategy:
      matrix:
        value: [one]
        exclude:
          - value: one
  no-matrix:
    runs-on: ubuntu-latest
""",
        encoding="utf-8",
    )

    report = audit(path)
    codes = {item.code for item in report.findings}

    assert {"MB003", "MB004", "MB006", "MB007", "MB008", "MB010"} <= codes
    assert severity("info") == "info"
    with pytest.raises(ValueError):
        severity("fatal")


def test_nested_matrix_value_and_missing_file_are_input_errors(tmp_path: Path) -> None:
    nested = tmp_path / "nested.yml"
    nested.write_text(
        "jobs:\n  test:\n    strategy:\n      matrix:\n        value: [[one]]\n", encoding="utf-8"
    )

    with pytest.raises(MatrixBeaconInputError):
        audit(nested)
    with pytest.raises(MatrixBeaconInputError):
        audit(tmp_path / "missing.yml")


def test_invalid_yaml_is_an_input_error(tmp_path: Path) -> None:
    path = tmp_path / "invalid.yml"
    path.write_text("jobs: [\n", encoding="utf-8")

    with pytest.raises(MatrixBeaconInputError):
        audit(path)
