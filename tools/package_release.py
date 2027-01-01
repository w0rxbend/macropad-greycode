#!/usr/bin/env python3
"""Bundle a verified greycode release archive (.tar.gz) and SHA-256 checksum.

Usage:
    python3 tools/package_release.py --version v1.0.0 --out .build/release --verify
    python3 tools/package_release.py --version v1.0.0 --host-bin-dir host/target/release --out dist --verify
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import os
import re
import stat
import struct
import sys
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

UF2_MAGIC_START0 = 0x0A324655
UF2_MAGIC_START1 = 0x9E5D5157
UF2_BLOCK_SIZE = 512

KICAD_FILES = (
    "fp-lib-table",
    "greycode.kicad_pcb",
    "greycode.kicad_pro",
    "greycode.kicad_sch",
    "greycode.kicad_sym",
    "sym-lib-table",
)

CASE_PARTS = ("base", "top", "knob", "lens", "light_strip")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_version(version: str) -> str:
    if not version or not re.fullmatch(r"[A-Za-z0-9._+-]+", version):
        raise ValueError(f"invalid release version: {version!r}")
    if ".." in version or version.startswith("."):
        raise ValueError(f"invalid release version: {version!r}")
    return version


def validate_uf2(path: Path) -> None:
    data = path.read_bytes()
    if len(data) < UF2_BLOCK_SIZE or len(data) % UF2_BLOCK_SIZE != 0:
        raise ValueError(f"{path}: UF2 size {len(data)} is not a non-zero multiple of {UF2_BLOCK_SIZE}")
    magic0, magic1 = struct.unpack("<II", data[:8])
    if (magic0, magic1) != (UF2_MAGIC_START0, UF2_MAGIC_START1):
        raise ValueError(f"{path}: bad UF2 magic ({magic0:#010x}, {magic1:#010x})")


def validate_pdf(path: Path) -> None:
    header = path.read_bytes()[:5]
    if header != b"%PDF-":
        raise ValueError(f"{path}: missing %PDF- header (got {header!r})")


def collect_entries(root: Path, host_bin_dir: Path | None) -> list[tuple[str, Path, int]]:
    """Return sorted (archive_rel_path, source_path, mode) tuples for the release bundle."""
    entries: dict[str, tuple[Path, int]] = {}

    def add_file(rel: str, src: Path, executable: bool = False) -> None:
        if not src.is_file():
            raise FileNotFoundError(f"required release asset missing: {src}")
        if src.stat().st_size == 0:
            raise ValueError(f"required release asset is empty: {src}")
        mode = 0o755 if executable else 0o644
        if rel in entries:
            raise ValueError(f"duplicate archive path: {rel}")
        entries[rel] = (src, mode)

    def add_tree(rel_prefix: str, src_dir: Path, *, exclude_names: set[str] | None = None) -> None:
        if not src_dir.is_dir():
            raise FileNotFoundError(f"required release directory missing: {src_dir}")
        skip = exclude_names or set()
        added = 0
        for path in sorted(src_dir.rglob("*")):
            if not path.is_file():
                continue
            rel_parts = path.relative_to(src_dir).parts
            if any(part in skip or part.endswith(".lck") or part == "__pycache__" for part in rel_parts):
                continue
            rel = f"{rel_prefix}/{'/'.join(rel_parts)}"
            add_file(rel, path, executable=bool(path.stat().st_mode & stat.S_IXUSR))
            added += 1
        if added == 0:
            raise ValueError(f"release directory produced no files: {src_dir}")

    # Top-level project files
    add_file("README.md", root / "README.md")
    add_file("LICENSE", root / "LICENSE")
    add_file("board.toml", root / "board.toml")
    if (root / "CHANGELOG.md").is_file():
        add_file("CHANGELOG.md", root / "CHANGELOG.md")

    # Firmware binary and Vial definition
    uf2_path = root / "firmware/dist/greycode_vial.uf2"
    validate_uf2(uf2_path)
    add_file("firmware/greycode_vial.uf2", uf2_path)
    add_file("firmware/vial.json", root / "firmware/greycode/keymaps/vial/vial.json")

    # Guide PDFs and documentation
    build_guide = root / "docs/greycode-build-guide.pdf"
    schematic_pdf = root / "docs/images/pcb/schematic.pdf"
    validate_pdf(build_guide)
    validate_pdf(schematic_pdf)
    add_file("docs/greycode-build-guide.pdf", build_guide)
    add_file("docs/schematic.pdf", schematic_pdf)
    add_file("docs/architecture.md", root / "docs/architecture.md")
    add_file("docs/protocol.md", root / "docs/protocol.md")
    add_file("docs/pcb-README.md", root / "pcb/README.md")
    add_file("docs/cad-README.md", root / "cad/README.md")
    add_file("docs/cad-PRINT.md", root / "cad/PRINT.md")
    if (root / "cad/VARIANTS.md").is_file():
        add_file("docs/cad-VARIANTS.md", root / "cad/VARIANTS.md")
    add_file("docs/host-README.md", root / "host/README.md")
    add_file("docs/configurator-README.md", root / "configurator/README.md")
    add_file("docs/freecad-README.md", root / "freecad/README.md")
    add_tree("docs/images", root / "docs/images")

    # CAD exports: CNC aluminium case, FDM-printable case, and optional Signature Edition variants
    for variant, src_subdir in (("cnc", "cad/exports"), ("fdm-print", "cad/exports_print")):
        src_dir = root / src_subdir
        add_file(f"cad/{variant}/assembly.step", src_dir / "assembly.step")
        add_file(f"cad/{variant}/checks.json", src_dir / "checks.json")
        for part in CASE_PARTS:
            add_file(f"cad/{variant}/{part}.stl", src_dir / f"{part}.stl")
            add_file(f"cad/{variant}/{part}.step", src_dir / f"{part}.step")
    variants_root = root / "cad/exports_variants"
    if variants_root.is_dir():
        for vdir in sorted(p for p in variants_root.iterdir() if p.is_dir()):
            add_tree(f"cad/variants/{vdir.name}", vdir)

    # PCB fabrication files (production-verified Rev 1)
    gerber_zip = root / "pcb/fab/greycode-gerbers.zip"
    if not zipfile.is_zipfile(gerber_zip):
        raise ValueError(f"{gerber_zip}: not a valid zip archive")
    add_file("pcb/fab/greycode-gerbers.zip", gerber_zip)
    add_file("pcb/fab/bom-jlcpcb.csv", root / "pcb/fab/bom-jlcpcb.csv")
    add_file("pcb/fab/cpl-jlcpcb.csv", root / "pcb/fab/cpl-jlcpcb.csv")
    add_file("pcb/fab/board-sha256.txt", root / "pcb/fab/board-sha256.txt")
    add_tree("pcb/fab/gerbers", root / "pcb/fab/gerbers")

    # PCB KiCad 9 design files, libraries, and reports
    for name in KICAD_FILES:
        add_file(f"pcb/kicad/{name}", root / "pcb/kicad" / name)
    add_tree("pcb/lib", root / "pcb/lib")
    add_file("pcb/netlist.txt", root / "pcb/netlist.txt")
    add_file("pcb/routing.txt", root / "pcb/routing.txt")

    # Host daemon config, udev rule, systemd unit, and optional prebuilt Linux binaries
    add_file("host/config.example.toml", root / "host/config.example.toml")
    add_file("host/udev/70-greycode.rules", root / "host/udev/70-greycode.rules")
    add_file("host/systemd/greyd.service", root / "host/systemd/greyd.service")
    if host_bin_dir is not None:
        for bin_name in ("greyd", "greyctl"):
            add_file(f"host/bin/{bin_name}", host_bin_dir / bin_name, executable=True)

    # FreeCAD bridge add-on
    add_tree("freecad/GreycodeBridge", root / "freecad/GreycodeBridge")

    return [(rel, src, mode) for rel, (src, mode) in sorted(entries.items())]


def build_archive(
    root: Path,
    version: str,
    out_dir: Path,
    *,
    host_bin_dir: Path | None = None,
    mtime: int = 0,
) -> tuple[Path, Path]:
    version = validate_version(version)
    entries = collect_entries(root, host_bin_dir)

    out_dir.mkdir(parents=True, exist_ok=True)
    prefix = f"greycode-{version}"
    tar_path = out_dir / f"{prefix}.tar.gz"
    sha_path = out_dir / f"{prefix}.tar.gz.sha256"

    checksum_lines: list[str] = []
    for rel, src, _ in entries:
        checksum_lines.append(f"{sha256_file(src)}  {rel}")
    checksum_bytes = ("\n".join(checksum_lines) + "\n").encode("utf-8")

    with tar_path.open("wb") as raw_fh:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_fh, mtime=mtime) as gz_fh:
            with tarfile.open(fileobj=gz_fh, mode="w", format=tarfile.PAX_FORMAT) as tf:
                all_items: list[tuple[str, bytes, int]] = []
                for rel, src, mode in entries:
                    all_items.append((rel, src.read_bytes(), mode))
                all_items.append(("SHA256SUMS", checksum_bytes, 0o644))
                all_items.sort(key=lambda item: item[0])

                for rel, data, mode in all_items:
                    info = tarfile.TarInfo(name=f"{prefix}/{rel}")
                    info.size = len(data)
                    info.mode = mode
                    info.mtime = mtime
                    info.uid = 0
                    info.gid = 0
                    info.uname = ""
                    info.gname = ""
                    tf.addfile(info, io.BytesIO(data))

    archive_digest = sha256_file(tar_path)
    sha_path.write_text(f"{archive_digest}  {tar_path.name}\n", encoding="utf-8")
    return tar_path, sha_path


def verify_archive(tar_path: Path, sha_path: Path, version: str, *, expect_host_bins: bool = False) -> int:
    prefix = f"greycode-{version}/"

    recorded = sha_path.read_text(encoding="utf-8").strip()
    expected_line = f"{sha256_file(tar_path)}  {tar_path.name}"
    if recorded != expected_line:
        raise ValueError(f"{sha_path}: checksum mismatch ({recorded!r} != {expected_line!r})")

    members: dict[str, bytes] = {}
    with tarfile.open(tar_path, mode="r:gz") as tf:
        for info in tf.getmembers():
            if not info.isfile():
                continue
            if not info.name.startswith(prefix):
                raise ValueError(f"unexpected archive member outside {prefix}: {info.name}")
            rel = info.name[len(prefix) :]
            if rel.endswith(".lck") or "__pycache__" in rel.split("/"):
                raise ValueError(f"disallowed transient file in archive: {rel}")
            extracted = tf.extractfile(info)
            assert extracted is not None
            members[rel] = extracted.read()

    if "SHA256SUMS" not in members:
        raise ValueError("archive missing SHA256SUMS")

    recorded_sums: dict[str, str] = {}
    for line in members["SHA256SUMS"].decode("utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        recorded_sums[rel] = digest

    content_files = {rel: data for rel, data in members.items() if rel != "SHA256SUMS"}
    if set(recorded_sums) != set(content_files):
        missing = sorted(set(content_files) - set(recorded_sums))
        extra = sorted(set(recorded_sums) - set(content_files))
        raise ValueError(f"SHA256SUMS mismatch: missing={missing}, extra={extra}")

    for rel, data in content_files.items():
        if sha256_bytes(data) != recorded_sums[rel]:
            raise ValueError(f"SHA256SUMS digest mismatch for {rel}")

    required = [
        "README.md",
        "LICENSE",
        "board.toml",
        "firmware/greycode_vial.uf2",
        "firmware/vial.json",
        "docs/greycode-build-guide.pdf",
        "docs/schematic.pdf",
        "docs/architecture.md",
        "docs/protocol.md",
        "pcb/fab/greycode-gerbers.zip",
        "pcb/fab/bom-jlcpcb.csv",
        "pcb/fab/cpl-jlcpcb.csv",
        "pcb/fab/board-sha256.txt",
        "pcb/kicad/greycode.kicad_pcb",
        "pcb/kicad/greycode.kicad_sch",
        "host/config.example.toml",
        "host/udev/70-greycode.rules",
        "host/systemd/greyd.service",
    ]
    for variant in ("cnc", "fdm-print"):
        required.append(f"cad/{variant}/assembly.step")
        for part in CASE_PARTS:
            required.append(f"cad/{variant}/{part}.stl")
            required.append(f"cad/{variant}/{part}.step")
    if expect_host_bins:
        required.extend(["host/bin/greyd", "host/bin/greyctl"])

    missing_required = [rel for rel in required if rel not in content_files]
    if missing_required:
        raise ValueError(f"archive missing required files: {missing_required}")

    return len(members)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build and verify a greycode release tarball.")
    parser.add_argument("--version", required=True, help="Release version or tag (e.g. v1.0.0)")
    parser.add_argument("--out", required=True, type=Path, help="Output directory for tarball and checksum")
    parser.add_argument(
        "--host-bin-dir",
        type=Path,
        default=None,
        help="Optional directory containing prebuilt greyd and greyctl binaries",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=ROOT,
        help="Repository root directory (default: auto-detected)",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify archive structure, required assets, and SHA-256 checksums after creation",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    mtime = int(os.environ.get("SOURCE_DATE_EPOCH", "0"))
    tar_path, sha_path = build_archive(
        args.root.resolve(),
        args.version,
        args.out.resolve(),
        host_bin_dir=args.host_bin_dir.resolve() if args.host_bin_dir else None,
        mtime=mtime,
    )
    size_mib = tar_path.stat().st_size / (1024 * 1024)
    print(f"created {tar_path} ({size_mib:.2f} MiB)")
    print(f"created {sha_path}")

    if args.verify:
        count = verify_archive(tar_path, sha_path, args.version, expect_host_bins=args.host_bin_dir is not None)
        print(f"verified {tar_path.name}: {count} files, all required assets and SHA-256 checksums OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
