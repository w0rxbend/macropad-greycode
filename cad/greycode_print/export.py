"""STEP per printed part in case coordinates (the frame of cad/exports, so the two variants overlay),
STL per part lying on its bed face, one assembly STEP with the reference parts. Every file is read back.
"""

from pathlib import Path

from build123d import Compound, Part, export_step, import_step

from greycode_case.assembly import CASE_PARTS

from . import plate
from .assembly import assembly, case_parts
from .spec import PARTS


def export_all(folder: Path) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    faults = 0
    for name, solid in case_parts().items():
        stem = folder / name.replace(" ", "_")
        solid.label = name
        export_step(solid, stem.with_suffix(".step"))
        faults += _verify_step(stem.with_suffix(".step"), solid, 1) + _export_stl(stem.with_suffix(".stl"), name, solid)
    pad = Compound(label="greycode print", children=[_labelled(name, solid) for name, solid in assembly().items()])
    export_step(pad, folder / "assembly.step")
    faults += _verify_step(folder / "assembly.step", pad, len(pad.solids()))
    print(f"exported {len(CASE_PARTS)} parts and assembly.step to {folder}; {faults} faults reading them back")
    return 1 if faults else 0


def _labelled(name: str, solid: Part) -> Part:
    solid.label = name
    return solid


def _verify_step(path: Path, original, solids: int) -> int:
    back = import_step(path)
    volume_error = abs(back.volume - original.volume) / original.volume
    ok = len(back.solids()) == solids and back.is_valid and volume_error < 1e-4
    print(f"  {path.name}: {len(back.solids())} solids, valid {back.is_valid}, volume off by {volume_error:.1e}")
    return 0 if ok else 1


def _export_stl(path: Path, name: str, solid: Part) -> int:
    """The part turned onto its bed face, written and judged by the routine the checks use."""
    bed_face = PARTS[name].bed_face
    bedded = plate.on_bed(solid, bed_face)
    found = plate.stl_verdict(plate.write_stl(bedded, path), bedded)
    print(
        f"  {path.name}: {found['triangles']} triangles, watertight {found['watertight']}, {bed_face} face on the bed "
        f"(lowest point {found['lowest_mm']}, contact {found['bed_contact_mm2']} mm^2), "
        f"volume off by {found['volume_error']:.1e}"
    )
    return 0 if found["ok"] else 1
