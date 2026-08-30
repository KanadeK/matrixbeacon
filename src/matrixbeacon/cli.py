from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .engine import MatrixBeaconInputError, audit, exit_status, severity
from .render import to_html, to_json, to_sarif, to_terminal


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="matrixbeacon", description="Audit GitHub Actions matrix expansion"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    audit_parser = commands.add_parser("audit", help="audit one workflow YAML file")
    audit_parser.add_argument("workflow", type=Path)
    audit_parser.add_argument(
        "--format", choices=["terminal", "json", "html", "sarif"], default="terminal"
    )
    audit_parser.add_argument("--output", type=Path)
    audit_parser.add_argument("--fail-on", choices=["error", "warning", "info"], default="warning")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command != "audit":
        return 2
    try:
        report = audit(args.workflow)
        output = {
            "terminal": to_terminal,
            "json": to_json,
            "html": to_html,
            "sarif": to_sarif,
        }[args.format](report)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(output, encoding="utf-8", newline="\n")
        else:
            sys.stdout.write(output)
        return exit_status(report, severity(args.fail_on))
    except (MatrixBeaconInputError, OSError, ValueError) as exc:
        print(f"MatrixBeacon error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
