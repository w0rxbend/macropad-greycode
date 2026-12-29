"""Unit tests for tools/package_release.py."""

from __future__ import annotations

import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parent
sys.path.insert(0, str(TOOLS_DIR))

import package_release  # noqa: E402


class PackageReleaseTest(unittest.TestCase):
    def test_validate_version_rejects_traversal(self) -> None:
        self.assertEqual(package_release.validate_version("v1.0.0"), "v1.0.0")
        self.assertEqual(package_release.validate_version("v1.0.0-rc.1"), "v1.0.0-rc.1")
        for bad in ("", "../v1", "v1/2", ".hidden", "v1..2", "v1 0"):
            with self.assertRaises(ValueError):
                package_release.validate_version(bad)

    def test_builds_deterministic_verified_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_a = Path(tmp) / "a"
            out_b = Path(tmp) / "b"
            tar_a, sha_a = package_release.build_archive(ROOT, "v1.0.0", out_a)
            tar_b, sha_b = package_release.build_archive(ROOT, "v1.0.0", out_b)

            count = package_release.verify_archive(tar_a, sha_a, "v1.0.0")
            self.assertGreater(count, 40)
            self.assertEqual(sha_a.read_text(), sha_b.read_text())
            self.assertEqual(tar_a.read_bytes(), tar_b.read_bytes())

    def test_includes_optional_host_binaries_as_executable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_bins = tmp_path / "bins"
            fake_bins.mkdir()
            (fake_bins / "greyd").write_bytes(b"\x7fELFfake-greyd")
            (fake_bins / "greyctl").write_bytes(b"\x7fELFfake-greyctl")

            tar_path, sha_path = package_release.build_archive(
                ROOT, "v1.0.0", tmp_path / "out", host_bin_dir=fake_bins
            )
            package_release.verify_archive(tar_path, sha_path, "v1.0.0", expect_host_bins=True)

            with tarfile.open(tar_path, mode="r:gz") as tf:
                greyd_info = tf.getmember("greycode-v1.0.0/host/bin/greyd")
                greyctl_info = tf.getmember("greycode-v1.0.0/host/bin/greyctl")
                self.assertEqual(greyd_info.mode, 0o755)
                self.assertEqual(greyctl_info.mode, 0o755)


if __name__ == "__main__":
    unittest.main()
