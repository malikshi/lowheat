"""Tests for the lean v2 Tier-1 installer."""

from __future__ import annotations

import os
import sys
import tempfile
try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import install  # noqa: E402


class InstallerTest(unittest.TestCase):
    def test_all_harnesses_user_install_check_and_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            self.assertEqual(install.main(["--harness", "all", "--home", str(home)]), 0)
            self.assertEqual(install.main(["--harness", "all", "--home", str(home), "--check"]), 0)

            self.assertTrue((home / ".claude/CLAUDE.md").is_symlink())
            self.assertTrue((home / ".gemini/config/GEMINI.md").is_symlink())
            self.assertTrue((home / ".grok/rules/review.md").is_symlink())
            self.assertTrue((home / ".agents/skills/agents-contract").is_symlink())

            fx_agents = home / ".fx/AGENTS.md"
            fx_skill = home / ".fx/skills/agents-contract"
            self.assertTrue(fx_agents.is_file() and not fx_agents.is_symlink())
            self.assertTrue(fx_skill.is_dir() and not fx_skill.is_symlink())

            pycache = fx_skill / "__pycache__"
            pycache.mkdir()
            (pycache / "junk.pyc").write_bytes(b"\x00\xff")
            self.assertEqual(install.main(["--harness", "fx", "--home", str(home), "--check"]), 0)

            grok_rev = (home / ".grok/agents/reviewer.md").read_text(encoding="utf-8")
            self.assertIn("readonly: true", grok_rev)
            self.assertIn("disallowedTools:", grok_rev)
            self.assertIn("write_file", grok_rev)

            for name, expected_sandbox in (
                ("reviewer", "read-only"),
                ("auditor", "read-only"),
                ("builder", "workspace-write"),
            ):
                raw_toml = (home / f".codex/agents/{name}.toml").read_text(encoding="utf-8")
                if tomllib is not None:
                    parsed = tomllib.loads(raw_toml)
                    self.assertEqual(parsed["name"], name)
                    self.assertEqual(parsed["sandbox_mode"], expected_sandbox)
                else:
                    self.assertIn(f'name = "{name}"', raw_toml)
                    self.assertIn(f'sandbox_mode = "{expected_sandbox}"', raw_toml)
                    self.assertIn("developer_instructions = ", raw_toml)

            self.assertEqual(install.main(["--harness", "all", "--home", str(home), "--uninstall"]), 0)
            self.assertFalse((home / ".claude/AGENTS.md").exists())
            self.assertFalse(fx_agents.exists())
            self.assertFalse((home / ".codex/agents/reviewer.toml").exists())

    def test_opencode_populates_central_agents_skills(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            self.assertEqual(install.main(["--harness", "opencode", "--home", str(home)]), 0)
            self.assertTrue((home / ".agents/skills/agents-contract").is_symlink())
            opencode_rev = (home / ".config/opencode/agents/reviewer.md").read_text(encoding="utf-8")
            self.assertIn("mode: subagent", opencode_rev)
            self.assertIn("write: deny", opencode_rev)

    def test_agy_project_scope_omits_gemini_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            proj = Path(raw) / "proj"
            proj.mkdir()
            self.assertEqual(
                install.main(["--harness", "agy", "--scope", "project", "--root", str(proj)]),
                0,
            )
            self.assertTrue((proj / "AGENTS.md").is_file())
            self.assertFalse((proj / "GEMINI.md").exists())
            self.assertTrue((proj / ".agents/skills/ship-check-contract/SKILL.md").is_file())

    def test_project_symlink_escape_refused_even_with_force(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            outside = Path(raw) / "outside"
            outside.mkdir()
            proj = Path(raw) / "proj"
            proj.mkdir()
            (proj / ".claude").symlink_to(outside)

            rc = install.main(
                ["--harness", "claude", "--scope", "project", "--root", str(proj), "--force"]
            )
            self.assertEqual(rc, 1)
            self.assertEqual(list(outside.iterdir()), [])

    def test_self_install_refused(self) -> None:
        rc = install.main(["--harness", "claude", "--scope", "project", "--root", str(REPO_ROOT)])
        self.assertEqual(rc, 1)

    def test_foreign_non_utf8_file_refused_then_forced_without_bak(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            target = home / ".fx/AGENTS.md"
            target.parent.mkdir(parents=True)
            target.write_bytes(b"\x80\xfe\xffforeign")

            self.assertEqual(install.main(["--harness", "fx", "--home", str(home)]), 1)
            self.assertEqual(install.main(["--harness", "fx", "--home", str(home), "--force"]), 0)
            self.assertEqual([p.name for p in target.parent.glob("*.bak*")], [])

    def test_uninstall_decides_ownership_before_deleting_shared_links(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            self.assertEqual(install.main(["--harness", "claude,agents", "--home", str(home)]), 0)
            claude_skill = home / ".claude/skills/agents-contract"
            claude_skill.unlink()
            claude_skill.symlink_to(home / ".agents/skills/agents-contract")

            self.assertEqual(
                install.main(["--harness", "agents,claude", "--home", str(home), "--uninstall"]),
                0,
            )
            self.assertFalse(os.path.lexists(home / ".agents/skills/agents-contract"))
            self.assertFalse(os.path.lexists(claude_skill))


if __name__ == "__main__":
    unittest.main()
