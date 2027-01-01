"""Build the additional greycode case variants:
    cad/.venv/bin/python -B cad/build_variants.py [wedge | monolith | halo | all] [check | export | render | all]

The stock CNC (`greycode_case/`) and FDM (`greycode_print/`) cases are only read; nothing here
modifies them or writes bytecode into them.
"""

import sys

sys.dont_write_bytecode = True

import json  # noqa: E402
import os  # noqa: E402
from pathlib import Path  # noqa: E402

CAD = Path(__file__).resolve().parent
sys.path.insert(0, str(CAD))

from greycode_variants import VARIANTS, checks, export, render  # noqa: E402

EXPORTS_ROOT = Path(os.path.relpath(CAD / "exports_variants"))
IMAGES_ROOT = Path(os.path.relpath(CAD.parent / "docs" / "images" / "cad_variants"))


def run_check(variant) -> int:
    report = checks.run_all(variant)
    out = EXPORTS_ROOT / variant.META.key
    out.mkdir(parents=True, exist_ok=True)
    (out / "checks.json").write_text(json.dumps(report, indent=2) + "\n")
    print(checks.summary(report))
    problems = checks.failures(report)
    for problem in problems:
        print(f"FAIL [{variant.META.key}] {problem}")
    return 1 if problems else 0


def run_export(variant) -> int:
    return export.export_all(variant, EXPORTS_ROOT / variant.META.key)


def run_render(variant) -> int:
    return render.render_all(variant, IMAGES_ROOT / variant.META.key)


ACTIONS = {
    "check": run_check,
    "export": run_export,
    "render": run_render,
}


def _usage() -> int:
    variants = " | ".join([*VARIANTS, "all"])
    actions = " | ".join([*ACTIONS, "all"])
    print(f"usage: build_variants.py [{variants}] [{actions}]", file=sys.stderr)
    return 2


def main(arguments: list[str]) -> int:
    target = arguments[0] if len(arguments) >= 1 else "all"
    action = arguments[1] if len(arguments) >= 2 else "all"

    if target == "all":
        selected = list(VARIANTS.values())
    elif target in VARIANTS:
        selected = [VARIANTS[target]]
    else:
        return _usage()

    if action == "all":
        runs = list(ACTIONS.values())
    elif action in ACTIONS:
        runs = [ACTIONS[action]]
    else:
        return _usage()

    rc = 0
    for variant in selected:
        for run in runs:
            rc = max(rc, run(variant))
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
