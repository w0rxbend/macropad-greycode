"""Build the printed greycode case: `python cad/build_print.py check | export | render | all`.

The CNC case (build.py, greycode_case/, exports/) is only read. Nothing here writes into it, not
even bytecode: greycode_case/__pycache__ would otherwise be rewritten by the import.
"""

import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

CAD = Path(__file__).resolve().parent
sys.path.insert(0, str(CAD))

from greycode_print import checks, export, render  # noqa: E402

# Relative to where the command runs, so the printed lines hold no home directory.
EXPORTS = Path(os.path.relpath(CAD / "exports_print"))
IMAGES = Path(os.path.relpath(CAD.parent / "docs" / "images" / "cad_print"))


def check() -> int:
    report = checks.run_all()
    EXPORTS.mkdir(exist_ok=True)
    (EXPORTS / "checks.json").write_text(json.dumps(report, indent=2) + "\n")
    print(checks.summary(report))
    problems = checks.failures(report)
    for problem in problems:
        print(f"FAIL {problem}")
    return 1 if problems else 0


COMMANDS = {
    "check": check,
    "export": lambda: export.export_all(EXPORTS),
    "render": lambda: render.render_all(IMAGES),
}


def main(arguments: list[str]) -> int:
    command = arguments[0] if arguments else "all"
    if command == "all":
        return max(run() for run in COMMANDS.values())
    if command not in COMMANDS:
        print(f"usage: build_print.py [{' | '.join([*COMMANDS, 'all'])}]", file=sys.stderr)
        return 2
    return COMMANDS[command]()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
