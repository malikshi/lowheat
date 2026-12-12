"""Tests for scripts/build.py mirror generation and drift checks."""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import build  # noqa: E402
import install  # noqa: E402


class BuildMirrorsTest(unittest.TestCase):
    def _stage_repo(self, tmp: Path) -> Path:
        shutil.copytree(REPO_ROOT / "contract", tmp / "contract")
        for skill in ("agents-contract", "ship-check-contract"):
            (tmp / ".agents/skills" / skill / "references").mkdir(parents=True)
        return tmp

    @unittest.skipUnless(install.symlinks_supported(), "symlink creation is not permitted here")
    def test_sync_check_drift_symlink_and_stray_dir_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = self._stage_repo(Path(raw))

            self.assertTrue(build.sync_mirrors(root, check=True))
            synced = build.sync_mirrors(root, check=False)
            self.assertEqual(len(synced), len(build.MIRRORS))
            self.assertEqual(build.sync_mirrors(root, check=True), [])

            # Symlinked mirror must be flagged as drift and replaced with a regular file.
            mirror = root / ".agents/skills/agents-contract/references/contract.md"
            mirror.unlink()
            mirror.symlink_to(root / "contract/AGENTS.md")

            # Stray file and stray subdirectory must both be caught and cleaned up.
            stray_file = root / ".agents/skills/agents-contract/references/RTK.md"
            stray_file.write_text("obsolete\n", encoding="utf-8")
            stray_dir = root / ".agents/skills/agents-contract/references/old_dir"
            stray_dir.mkdir()
            (stray_dir / "nested.md").write_text("nested\n", encoding="utf-8")

            drift = build.sync_mirrors(root, check=True)
            self.assertEqual(len(drift), 3)

            build.sync_mirrors(root, check=False)
            self.assertTrue(mirror.is_file() and not mirror.is_symlink())
            self.assertFalse(stray_file.exists())
            self.assertFalse(stray_dir.exists())
            self.assertEqual(build.sync_mirrors(root, check=True), [])

    def test_missing_source_fails_write_mode(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = self._stage_repo(Path(raw))
            (root / "contract/loop.md").unlink()
            self.assertEqual(build.main(["--root", str(root)]), 1)


if __name__ == "__main__":
    unittest.main()
