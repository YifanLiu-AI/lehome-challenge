"""Run the CPU checks from any directory, using only RoboTrace's lockfile."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    for command in (
        ["trace_plan.py", "demo"],
        ["trace_plan.py", "check"],
        ["-m", "unittest", "discover", "-v"],
    ):
        subprocess.run(
            ["uv", "run", "--locked", "python", "-B", *command],
            cwd=ROOT / "robotrace",
            check=True,
        )


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
