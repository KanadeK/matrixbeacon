# Spec: MatrixBeacon

## Objective

MatrixBeacon is a Python CLI and reusable GitHub Action for auditing the
actual combinations created by static GitHub Actions matrices. It targets
maintainers who need to review CI cost and coverage without running a workflow.

Success means a user can point it at a real workflow, receive deterministic
combinations and rule-level diagnostics, and make CI fail only when the
declared matrix has a concrete blocking problem.

## Commands

```console
matrixbeacon audit WORKFLOW.yml
matrixbeacon audit WORKFLOW.yml --format json --output report.json
matrixbeacon audit WORKFLOW.yml --format html --output report.html
matrixbeacon audit WORKFLOW.yml --format sarif --output report.sarif
python scripts/check.py
```

## Project structure

```text
src/matrixbeacon/       parser, expansion engine, findings, renderers, CLI
tests/                  unit and CLI acceptance tests
examples/               healthy and intentionally risky workflows
docs/                   research, rules, and troubleshooting
scripts/                deterministic demo and release gate
.github/                CI and composite action metadata
```

## Code style

The core is typed, immutable-at-boundary, and explicit about uncertainty:

```python
if is_expression(value):
    findings.append(finding("MB007", "warning", path, "Dynamic matrix is not expanded"))
    return Expansion.unknown()
```

No fallback combination is invented for a dynamic expression. Public result
objects use stable dictionaries only at the renderer boundary.

## Testing strategy

- Unit tests cover Cartesian expansion, include/exclude semantics, diagnostics,
  dynamic values, and output escaping.
- CLI tests cover exit codes and all output formats.
- Fixtures provide a clean workflow and known-bad workflow.
- The release gate requires at least 90% branch coverage for the package,
  Ruff, strict mypy, wheel/sdist creation, and an isolated install smoke.

## Boundaries

- Always: read local files only, preserve source paths as relative evidence,
  return stable exit codes, and run the full gate before a release.
- Ask first: changing GitHub workflow execution semantics, adding network
  fetching, or adding a runtime expression evaluator.
- Never: execute workflow commands, upload workflow contents, invent values for
  dynamic matrices, or commit credentials.

## Success criteria

1. A static matrix is expanded in documented order with deterministic output.
2. Include entries that match no original combination and excludes that match no
   produced combination are visible in the report.
3. Dynamic matrices are reported as unknown with the source location preserved.
4. JSON, HTML, and SARIF contain the same findings and combination counts.
5. Clean input exits 0; the risky fixture exits 1; malformed YAML exits 2.
6. A fresh environment can build and install the wheel, then run the CLI.

## Open questions

None for v0.1.0. Full GitHub expression semantics and live-run telemetry are
deliberately outside the MVP.
