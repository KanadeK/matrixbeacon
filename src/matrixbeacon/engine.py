from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from math import ceil
from pathlib import Path
from typing import Literal, cast

import yaml

Severity = Literal["error", "warning", "info"]


class MatrixBeaconInputError(ValueError):
    """The workflow cannot be audited as a YAML workflow."""


@dataclass(frozen=True)
class Finding:
    code: str
    severity: Severity
    path: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "severity": self.severity,
            "path": self.path,
            "message": self.message,
        }


@dataclass(frozen=True)
class JobReport:
    job_id: str
    dimensions: dict[str, list[str]]
    combinations: list[dict[str, str]]
    dynamic: bool
    include_count: int
    exclude_count: int
    max_parallel: int | None
    parallel_waves: int | None
    findings: list[Finding]

    def as_dict(self) -> dict[str, object]:
        return {
            "job_id": self.job_id,
            "dimensions": self.dimensions,
            "combinations": self.combinations,
            "combination_count": len(self.combinations) if not self.dynamic else None,
            "dynamic": self.dynamic,
            "include_count": self.include_count,
            "exclude_count": self.exclude_count,
            "max_parallel": self.max_parallel,
            "parallel_waves": self.parallel_waves,
            "findings": [item.as_dict() for item in self.findings],
        }


@dataclass(frozen=True)
class AuditReport:
    workflow: str
    jobs: list[JobReport]
    findings: list[Finding]

    def as_dict(self) -> dict[str, object]:
        return {
            "schema_version": "matrixbeacon-1",
            "workflow": self.workflow,
            "job_count": len(self.jobs),
            "jobs": [job.as_dict() for job in self.jobs],
            "findings": [item.as_dict() for item in self.findings],
        }


def _finding(code: str, severity: Severity, path: str, message: str) -> Finding:
    return Finding(code=code, severity=severity, path=path, message=message)


def _is_expression(value: object) -> bool:
    return isinstance(value, str) and "${{" in value


def _mapping(value: object, path: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise MatrixBeaconInputError(f"{path} must be a mapping")
    return {str(key): item for key, item in value.items()}


def _scalar_text(value: object, path: str) -> str:
    if isinstance(value, dict | list):
        raise MatrixBeaconInputError(f"{path} must contain scalar values")
    return str(value)


def _load_yaml(path: Path) -> dict[str, object]:
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise MatrixBeaconInputError(f"cannot read {path}: {exc}") from exc
    try:
        # BaseLoader avoids YAML 1.1 coercion of the GitHub workflow key `on`.
        value = yaml.load(source, Loader=yaml.BaseLoader)
    except yaml.YAMLError as exc:
        raise MatrixBeaconInputError(f"invalid YAML in {path}: {exc}") from exc
    return _mapping(value, "workflow")


def _matches(candidate: dict[str, str], rule: dict[str, str]) -> bool:
    return all(candidate.get(key) == value for key, value in rule.items())


def _can_merge(candidate: dict[str, str], addition: dict[str, str]) -> bool:
    return all(key not in candidate or candidate[key] == value for key, value in addition.items())


def _expand_matrix(
    matrix_value: object, job_id: str
) -> tuple[dict[str, list[str]], list[dict[str, str]], bool, list[Finding], int, int]:
    findings: list[Finding] = []
    base_path = f"jobs.{job_id}.strategy.matrix"
    if _is_expression(matrix_value):
        findings.append(
            _finding(
                "MB007", "info", base_path, "Dynamic matrix expression cannot be expanded offline"
            )
        )
        return {}, [], True, findings, 0, 0

    matrix = _mapping(matrix_value, base_path)
    dimensions: dict[str, list[str]] = {}
    dynamic = False
    for key, raw_values in matrix.items():
        if key in {"include", "exclude"}:
            continue
        path = f"{base_path}.{key}"
        if _is_expression(raw_values):
            findings.append(
                _finding(
                    "MB007", "info", path, "Dynamic matrix dimension cannot be expanded offline"
                )
            )
            dynamic = True
            continue
        if not isinstance(raw_values, list):
            findings.append(_finding("MB003", "error", path, "Matrix dimension must be an array"))
            continue
        if not raw_values:
            findings.append(_finding("MB001", "error", path, "Matrix dimension is empty"))
        values = [_scalar_text(item, path) for item in raw_values]
        dimensions[key] = values
        if len(set(values)) != len(values):
            findings.append(
                _finding("MB002", "warning", path, "Matrix dimension contains duplicate values")
            )

    if dynamic:
        return dimensions, [], True, findings, 0, 0

    dimension_names = list(dimensions)
    combinations = (
        [
            dict(zip(dimension_names, values, strict=True))
            for values in product(*(dimensions[name] for name in dimension_names))
        ]
        if dimensions
        else []
    )
    original = [item.copy() for item in combinations]

    include_count = 0
    raw_include = matrix.get("include", [])
    if _is_expression(raw_include):
        findings.append(
            _finding(
                "MB007",
                "info",
                f"{base_path}.include",
                "Dynamic include cannot be expanded offline",
            )
        )
        dynamic = True
    elif not isinstance(raw_include, list):
        findings.append(
            _finding("MB004", "error", f"{base_path}.include", "include must be an array")
        )
    else:
        include_count = len(raw_include)
        for index, raw_item in enumerate(raw_include):
            path = f"{base_path}.include[{index}]"
            if not isinstance(raw_item, dict):
                findings.append(_finding("MB004", "error", path, "include entry must be a mapping"))
                continue
            addition = {key: _scalar_text(value, path) for key, value in raw_item.items()}
            matched = 0
            for position, candidate in enumerate(original):
                if _can_merge(candidate, addition):
                    combinations[position] = {**combinations[position], **addition}
                    matched += 1
            if matched == 0:
                combinations.append(addition)
                findings.append(
                    _finding("MB005", "info", path, "include entry adds a new matrix combination")
                )

    exclude_count = 0
    raw_exclude = matrix.get("exclude", [])
    if _is_expression(raw_exclude):
        findings.append(
            _finding(
                "MB007",
                "info",
                f"{base_path}.exclude",
                "Dynamic exclude cannot be expanded offline",
            )
        )
        dynamic = True
    elif not isinstance(raw_exclude, list):
        findings.append(
            _finding("MB004", "error", f"{base_path}.exclude", "exclude must be an array")
        )
    else:
        exclude_count = len(raw_exclude)
        for index, raw_item in enumerate(raw_exclude):
            path = f"{base_path}.exclude[{index}]"
            if not isinstance(raw_item, dict):
                findings.append(_finding("MB004", "error", path, "exclude entry must be a mapping"))
                continue
            rule = {key: _scalar_text(value, path) for key, value in raw_item.items()}
            matching = [item for item in combinations if _matches(item, rule)]
            if not matching:
                findings.append(
                    _finding(
                        "MB006", "warning", path, "exclude entry matches no produced combination"
                    )
                )
            combinations = [item for item in combinations if not _matches(item, rule)]

    return dimensions, combinations, dynamic, findings, include_count, exclude_count


def audit(path: str | Path) -> AuditReport:
    workflow_path = Path(path)
    data = _load_yaml(workflow_path)
    jobs_value = data.get("jobs", {})
    jobs = _mapping(jobs_value, "jobs")
    job_reports: list[JobReport] = []
    all_findings: list[Finding] = []

    for job_id, job_value in jobs.items():
        job = _mapping(job_value, f"jobs.{job_id}")
        strategy_value = job.get("strategy")
        if strategy_value is None:
            continue
        strategy = _mapping(strategy_value, f"jobs.{job_id}.strategy")
        if "matrix" not in strategy:
            continue
        (
            dimensions,
            combinations,
            dynamic,
            findings,
            include_count,
            exclude_count,
        ) = _expand_matrix(strategy["matrix"], job_id)
        configured_parallel: int | None = None
        raw_parallel = strategy.get("max-parallel")
        if raw_parallel is not None and not _is_expression(raw_parallel):
            try:
                configured_parallel = int(
                    _scalar_text(raw_parallel, f"jobs.{job_id}.strategy.max-parallel")
                )
            except ValueError:
                findings.append(
                    _finding(
                        "MB010",
                        "error",
                        f"jobs.{job_id}.strategy.max-parallel",
                        "max-parallel must be an integer",
                    )
                )
                configured_parallel = None
        if configured_parallel is not None and configured_parallel <= 0:
            findings.append(
                _finding(
                    "MB010",
                    "error",
                    f"jobs.{job_id}.strategy.max-parallel",
                    "max-parallel must be positive",
                )
            )
            configured_parallel = None
        waves = (
            None
            if dynamic or configured_parallel is None
            else ceil(len(combinations) / configured_parallel)
        )
        if not dynamic and not combinations and dimensions:
            findings.append(
                _finding(
                    "MB008",
                    "warning",
                    f"jobs.{job_id}.strategy.matrix",
                    "Matrix produces no combinations",
                )
            )
        job_report = JobReport(
            job_id=job_id,
            dimensions=dimensions,
            combinations=combinations,
            dynamic=dynamic,
            include_count=include_count,
            exclude_count=exclude_count,
            max_parallel=configured_parallel,
            parallel_waves=waves,
            findings=findings,
        )
        job_reports.append(job_report)
        all_findings.extend(findings)

    return AuditReport(workflow=str(workflow_path), jobs=job_reports, findings=all_findings)


def exit_status(report: AuditReport, fail_on: Severity = "warning") -> int:
    threshold = {"info": 1, "warning": 2, "error": 3}[fail_on]
    ranks = {"info": 1, "warning": 2, "error": 3}
    return 1 if any(ranks[item.severity] >= threshold for item in report.findings) else 0


def severity(value: str) -> Severity:
    if value not in {"error", "warning", "info"}:
        raise ValueError(value)
    return cast(Severity, value)
