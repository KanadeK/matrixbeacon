from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]
OUT = ROOT / "artifacts" / "demo"


def run(args: list[str], expected: int) -> None:
    completed = subprocess.run([sys.executable, *args], cwd=ROOT, text=True)
    if completed.returncode != expected:
        raise SystemExit(f"unexpected exit {completed.returncode}, expected {expected}: {args}")


def main() -> int:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    run(["-m", "matrixbeacon", "audit", "examples/healthy.yml"], 0)
    run(
        [
            "-m",
            "matrixbeacon",
            "audit",
            "examples/risky.yml",
            "--format",
            "json",
            "--output",
            str(OUT / "risky.json"),
        ],
        1,
    )
    print(f"demo reports: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
