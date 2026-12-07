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


class BuildMirrorsTest(unittest.TestCase):
    def _stage_repo(self, tmp: Path) -> Path:
        shutil.copytree(REPO_ROOT / "contract", tmp / "contract")
        for skill in ("agents-contract", "ship-check-contract"):
            (tmp / ".agents/skills" / skill / "references").mkdir(parents=True)
        return tmp

    def test_sync_check_drift_and_stray_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = self._stage_repo(Path(raw))

            self.assertTrue(build.sync_mirrors(root, check=True))
            synced = build.sync_mirrors(root, check=False)
            self.assertEqual(len(synced), len(build.MIRRORS))
            self.assertEqual(build.sync_mirrors(root, check=True), [])

            mirror = root / ".agents/skills/agents-contract/references/contract.md"
            mirror.write_text("stale\n", encoding="utf-8")
            stray = root / ".agents/skills/agents-contract/references/RTK.md"
            stray.write_text("obsolete\n", encoding="utf-8")

            drift = build.sync_mirrors(root, check=True)
            self.assertEqual(len(drift), 2)

            build.sync_mirrors(root, check=False)
            self.assertFalse(stray.exists())
            self.assertEqual(build.sync_mirrors(root, check=True), [])


if __name__ == "__main__":
    unittest.main()
