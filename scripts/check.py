from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[1]


def run(*args: str) -> None:
    print("$", " ".join(args))
    subprocess.run(args, cwd=ROOT, check=True)


def main() -> int:
    temp_root = ROOT / ".tmp"
    temp_root.mkdir(exist_ok=True)
    run(
        sys.executable,
        "-m",
        "coverage",
        "run",
        "--branch",
        "-m",
        "pytest",
        "--basetemp=.tmp/pytest",
        "-p",
        "no:cacheprovider",
    )
    run(sys.executable, "-m", "coverage", "report", "--fail-under=90")
    run(sys.executable, "-m", "ruff", "check", "src", "tests", "scripts")
    run(sys.executable, "-m", "mypy", "src")
    run(sys.executable, "scripts/demo.py")
    dist = ROOT / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    run(sys.executable, "-m", "build", "--wheel", "--sdist", "--outdir", str(dist))
    package_venv = ROOT / ".tmp" / "package-venv"
    if package_venv.exists():
        shutil.rmtree(package_venv)
    run(sys.executable, "-m", "venv", "--system-site-packages", str(package_venv))
    venv_python = package_venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    wheel = next(dist.glob("*.whl"))
    run(str(venv_python), "-m", "pip", "install", "--no-deps", str(wheel))
    run(
        str(venv_python),
        "-m",
        "matrixbeacon",
        "audit",
        "examples/healthy.yml",
    )
    print("MatrixBeacon release gate: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
