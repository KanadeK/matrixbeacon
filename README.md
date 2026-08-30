# MatrixBeacon

Explainable GitHub Actions matrix expansion and coverage auditing.

`matrixbeacon` reads workflow YAML without executing it, expands static
`strategy.matrix` definitions, applies `include` and `exclude`, and reports
where a matrix is empty, duplicated, over-broad, dynamically defined, or
contains rules that match nothing. It answers the question that a syntax
linter cannot: **which jobs will this matrix actually create, and which rules
did not affect any job?**

It is local-first and read-only. It never contacts GitHub, starts a runner,
executes a `run:` step, or evaluates a runtime expression with invented data.

## Quick start

```console
python -m pip install matrixbeacon
matrixbeacon audit .github/workflows/ci.yml
matrixbeacon audit .github/workflows/ci.yml --format json --output matrix-report.json
matrixbeacon audit .github/workflows/ci.yml --format html --output matrix-report.html
```

Exit codes are stable for scripting:

| Code | Meaning |
| ---: | --- |
| 0 | The inspected workflow is valid and no blocking matrix finding was produced |
| 1 | A matrix policy finding was produced |
| 2 | The input, YAML, or output path could not be processed |

## Demonstration

The repository includes a passing matrix and a deliberately risky one:

```console
python scripts/demo.py
matrixbeacon audit examples/healthy.yml
matrixbeacon audit examples/risky.yml --format json --output artifacts/risky.json
```

The risky example should exit `1` and show a duplicate value, an unreachable
`exclude`, an `include` entry that becomes an extra job, and a dynamic matrix
that cannot be expanded statically.

## What is checked

- Cartesian expansion of static matrix dimensions.
- GitHub's ordered `include` behavior for original combinations.
- `exclude` matching and unreachable exclusion diagnostics.
- Duplicate dimension values and empty dimensions.
- Dynamic `${{ ... }}` matrices as explicit, unexpanded findings.
- `max-parallel` waves and a compact job-cost summary.
- Terminal, deterministic JSON, self-contained HTML, and SARIF output.

`matrixbeacon` does not claim to emulate every GitHub expression or runner
context. If a matrix is supplied by `needs.*.outputs`, an event payload, or
another runtime context, the report says that exact expansion is unavailable.

## Development

```console
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
python scripts/check.py
```

The complete gate runs formatting/linting, strict typing, tests with coverage,
both acceptance examples, wheel/sdist creation, and an isolated package smoke.
When a step fails, rerun that command first; the repair map is in
[`docs/troubleshooting.md`](docs/troubleshooting.md).

## GitHub Action

After checkout, the CLI can run as a composite action:

```yaml
steps:
  - uses: actions/checkout@v4
  - uses: KanadeK/matrixbeacon@v0.1.0
    with:
      workflow: .github/workflows/ci.yml
      format: sarif
      output: matrixbeacon.sarif
```

The action executes the same local engine as the CLI. No workflow job is
started by the action.

## Project status

MatrixBeacon is an alpha release. Static matrices are the supported MVP;
dynamic matrices are reported, not guessed. See [`SPEC.md`](SPEC.md) and
[`docs/RESEARCH.md`](docs/RESEARCH.md) for scope and competitor boundaries.

## License

MIT. See [`LICENSE`](LICENSE).
