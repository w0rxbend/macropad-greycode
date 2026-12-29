"""The committed board and order files belong together. Plain Python, no KiCad.

    python3 -m unittest discover -s pcb/gen -p 'test_*.py'

Fails when the routing report shows an unrouted pad, or when the board changed after the order files in
pcb/fab/ were written: by its hash (recorded by `make -C pcb fab`), and by file times where they mean something.
"""

from __future__ import annotations

import csv
import hashlib
import unittest
import zipfile
from pathlib import Path

import circuit

PCB_DIR = Path(__file__).resolve().parents[1]
BOARD_PATH = PCB_DIR / "kicad" / "greycode.kicad_pcb"
GERBER_DIR = PCB_DIR / "fab" / "gerbers"
ZIP_PATH = PCB_DIR / "fab" / "greycode-gerbers.zip"
PLACEMENT_PATH = PCB_DIR / "fab" / "cpl-jlcpcb.csv"
BOARD_HASH_PATH = PCB_DIR / "fab" / "board-sha256.txt"
ROUTING_REPORT_PATH = PCB_DIR / "routing.txt"
# A fresh checkout writes every file within a moment, in path order, so pcb/fab/ lands a little before
# pcb/kicad/. A board rebuilt after the order files is minutes newer.
CHECKOUT_SLACK_SECONDS = 10.0


class OrderFilesTest(unittest.TestCase):
    def test_every_pad_is_routed(self) -> None:
        first_line = ROUTING_REPORT_PATH.read_text().splitlines()[0]
        self.assertTrue(first_line.endswith("unrouted pads 0"), f"routing.txt: {first_line}")

    def test_order_files_were_written_from_this_board(self) -> None:
        recorded = BOARD_HASH_PATH.read_text().split()[0]
        actual = hashlib.sha256(BOARD_PATH.read_bytes()).hexdigest()
        self.assertEqual(recorded, actual, "the board changed after `make -C pcb fab`; run it again")

    def test_no_gerber_is_older_than_the_board(self) -> None:
        board_time = BOARD_PATH.stat().st_mtime
        gerbers = sorted(GERBER_DIR.glob("greycode-*"))
        self.assertTrue(gerbers, f"no Gerbers in {GERBER_DIR}")
        stale = [gerber.name for gerber in gerbers if gerber.stat().st_mtime < board_time - CHECKOUT_SLACK_SECONDS]
        self.assertEqual(stale, [], "Gerbers older than the board; run `make -C pcb fab`")

    def test_zip_holds_the_gerbers_and_drill_files_without_a_folder(self) -> None:
        """JLCPCB's guide asks for one archive of layer and drill files; the job file is not one of them."""
        on_disk = {path.name: path.read_bytes() for path in GERBER_DIR.glob("greycode-*") if path.suffix != ".gbrjob"}
        with zipfile.ZipFile(ZIP_PATH) as archive:
            zipped = {name: archive.read(name) for name in archive.namelist()}
        self.assertEqual(sorted(zipped), sorted(on_disk), f"{ZIP_PATH.name}: other files, or files in a folder")
        changed = [name for name in on_disk if zipped[name] != on_disk[name]]
        self.assertEqual(changed, [], f"{ZIP_PATH.name} differs from the Gerbers; run `make -C pcb fab`")

    def test_placement_angles_are_seen_from_the_face_the_part_sits_on(self) -> None:
        """JLCPCB turns a part counter-clockwise as seen from its own face. circuit.py gives a bottom part's
        angle as seen from the top, where the same turn runs clockwise."""
        with PLACEMENT_PATH.open() as placement_file:
            written = {row["Designator"]: int(row["Rotation"]) for row in csv.DictReader(placement_file)}
        wanted = {part.ref: round(part.rotation if part.side == circuit.TOP else -part.rotation) % 360
                  for part in circuit.all_parts() if part.machine_assembled}
        self.assertEqual(written, wanted)


if __name__ == "__main__":
    unittest.main()
