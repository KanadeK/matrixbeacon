import json

from matrixbeacon.engine import audit
from matrixbeacon.render import to_html, to_json, to_sarif, to_terminal


def test_renderers_are_consistent_and_html_escapes_workflow_text(tmp_path) -> None:
    workflow = tmp_path / "workflow.yml"
    workflow.write_text(
        """name: <unsafe>
jobs:
  test:
    strategy:
      matrix:
        value: ["<script>"]
""",
        encoding="utf-8",
    )
    report = audit(workflow)

    payload = json.loads(to_json(report))
    sarif = json.loads(to_sarif(report))
    html = to_html(report)

    assert payload["schema_version"] == "matrixbeacon-1"
    assert payload["jobs"][0]["combination_count"] == 1
    assert sarif["version"] == "2.1.0"
    assert "&lt;script&gt;" in html
    assert "<script>" not in html
    assert "No findings" in to_terminal(report)


def test_renderers_show_findings_and_truncate_long_combination_lists(tmp_path) -> None:
    workflow = tmp_path / "workflow.yml"
    values = ", ".join(f"v{number}" for number in range(13))
    workflow.write_text(
        f"jobs:\n  test:\n    strategy:\n      matrix:\n        value: [{values}]\n"
        "        exclude:\n          - value: missing\n",
        encoding="utf-8",
    )
    report = audit(workflow)

    terminal = to_terminal(report)
    html = to_html(report)
    sarif = json.loads(to_sarif(report))

    assert "more" in terminal
    assert "Findings" in terminal
    assert "exclude entry matches no produced combination" in html
    assert sarif["runs"][0]["results"]
