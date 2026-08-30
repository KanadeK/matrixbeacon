from __future__ import annotations

import html
import json
from typing import Any

from .engine import AuditReport, Finding, Severity


def to_json(report: AuditReport) -> str:
    return json.dumps(report.as_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _level(severity: Severity) -> str:
    return {"error": "error", "warning": "warning", "info": "note"}[severity]


def to_sarif(report: AuditReport) -> str:
    rules: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
    for finding in report.findings:
        rules.setdefault(
            finding.code,
            {"id": finding.code, "shortDescription": {"text": finding.message}},
        )
        results.append(
            {
                "ruleId": finding.code,
                "level": _level(finding.severity),
                "message": {"text": finding.message},
                "locations": [{"physicalLocation": {"artifactLocation": {"uri": report.workflow}}}],
                "properties": {"matrixbeaconPath": finding.path},
            }
        )
    payload = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {"driver": {"name": "MatrixBeacon", "rules": list(rules.values())}},
                "results": results,
            }
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _finding_line(finding: Finding) -> str:
    return f"  {finding.severity.upper():7} {finding.code:5} {finding.path}: {finding.message}"


def to_terminal(report: AuditReport) -> str:
    lines = [f"MatrixBeacon · {report.workflow}", f"Jobs with matrices: {len(report.jobs)}"]
    for job in report.jobs:
        count = "dynamic" if job.dynamic else str(len(job.combinations))
        wave_text = (
            f" · {job.parallel_waves} parallel wave(s)" if job.parallel_waves is not None else ""
        )
        lines.append(f"\n{job.job_id}: {count} combination(s){wave_text}")
        for combination in job.combinations[:12]:
            values = ", ".join(f"{key}={value}" for key, value in combination.items())
            lines.append(f"  - {values}")
        if len(job.combinations) > 12:
            lines.append(f"  … {len(job.combinations) - 12} more")
    if report.findings:
        lines.append("\nFindings")
        lines.extend(_finding_line(item) for item in report.findings)
    else:
        lines.append("\nNo findings")
    return "\n".join(lines) + "\n"


def to_html(report: AuditReport) -> str:
    title = html.escape(f"MatrixBeacon · {report.workflow}")
    rows: list[str] = []
    for finding in report.findings:
        rows.append(
            "<tr>"
            f"<td><code>{html.escape(finding.severity)}</code></td>"
            f"<td><code>{html.escape(finding.code)}</code></td>"
            f"<td><code>{html.escape(finding.path)}</code></td>"
            f"<td>{html.escape(finding.message)}</td>"
            "</tr>"
        )
    job_cards: list[str] = []
    for job in report.jobs:
        count = "dynamic" if job.dynamic else str(len(job.combinations))
        combo_rows = "".join(
            "<li>"
            + html.escape(", ".join(f"{key}={value}" for key, value in item.items()))
            + "</li>"
            for item in job.combinations[:100]
        )
        job_cards.append(
            f"<section><h2>{html.escape(job.job_id)} · {count} combination(s)</h2>"
            f"<p>include: {job.include_count} · exclude: {job.exclude_count}"
            f" · parallel waves: "
            f"{job.parallel_waves if job.parallel_waves is not None else 'unknown'}</p>"
            f"<ul>{combo_rows or '<li>No statically expanded combinations</li>'}</ul></section>"
        )
    finding_table = (
        "<table><thead><tr><th>Severity</th><th>Rule</th><th>Path</th><th>Message</th></tr></thead>"
        f"<tbody>{''.join(rows) or '<tr><td colspan=4>No findings</td></tr>'}</tbody></table>"
    )
    return f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1100px;margin:40px auto;
padding:0 20px;color:#18212f}}
section,table{{border:1px solid #d8dee9;border-radius:10px;margin:18px 0;padding:16px}}
table{{width:100%;border-collapse:collapse;padding:0}}
th,td{{padding:10px;text-align:left;border-bottom:1px solid #e7ebf0}}
code{{font-family:ui-monospace,monospace}}
h1{{margin-bottom:4px}} ul{{columns:2}}
@media(max-width:700px){{ul{{columns:1}}}}
</style>
<main><h1>MatrixBeacon</h1><p>{title}</p>{"".join(job_cards)}<h2>Findings</h2>{finding_table}</main>
"""
