"""Additional Rev 1 hardware-compatible case design options for greycode.

The stock CNC (`greycode_case/`) and FDM (`greycode_print/`) cases are only read, never modified.
"""

from . import halo, monolith, wedge

VARIANTS = {
    "wedge": wedge,
    "monolith": monolith,
    "halo": halo,
}

__all__ = ["VARIANTS", "halo", "monolith", "wedge"]
