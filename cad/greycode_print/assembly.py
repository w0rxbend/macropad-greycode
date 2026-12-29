"""The whole printed pad, case parts and reference parts, at rest or with every key and the knob
pressed. Parallel to greycode_case.assembly; that module's own functions build the CNC shells and
are not called."""

from functools import cache

from build123d import Part, Pos

from greycode_case import spec as cnc
from greycode_case.parts import light_strip
from greycode_case.reference import moving_parts

from . import parts, reference


@cache
def case_parts() -> dict[str, Part]:
    built = parts.built_parts()
    return {
        "top": built["top"].solid,
        "base": built["base"].solid,
        "knob": built["knob"].solid,
        "light strip": light_strip(),
        "lens": parts.lens(),
    }


@cache
def _static_references() -> dict[str, Part]:
    return reference.static_parts()


def assembly(pressed: bool = False) -> dict[str, Part]:
    solids = dict(case_parts())
    if pressed:
        solids["knob"] = Pos(0, 0, -cnc.EC11_PUSH) * solids["knob"]
    return solids | _static_references() | moving_parts(pressed)
