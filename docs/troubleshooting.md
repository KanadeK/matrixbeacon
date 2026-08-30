# Troubleshooting

Run the failed command by itself first, then rerun the full gate.

| Failure | Repair |
| --- | --- |
| `ModuleNotFoundError` | Install the editable development package with `python -m pip install -e ".[dev]"`. |
| `MB007` dynamic matrix warning | Supply a committed static matrix or review the runtime producer separately; MatrixBeacon does not guess values. |
| Exit code 1 on `examples/risky.yml` | Expected. The fixture is a negative acceptance path; do not weaken its assertions. |
| YAML parse error / exit 2 | Validate indentation and scalar syntax, then rerun `matrixbeacon audit WORKFLOW.yml`. |
| Package smoke cannot import | Build a fresh wheel, create a new virtual environment, install only that wheel, and rerun the CLI. |
