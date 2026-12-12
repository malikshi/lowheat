"""Tests for the lean v2 Tier-1 installer verified against Dec 2026 harness docs."""

from __future__ import annotations

import contextlib
import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import install  # noqa: E402


def make_junction(link: Path, target: Path) -> bool:
    if os.name != "nt":
        return False
    result = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True)
    return result.returncode == 0


class InstallerTest(unittest.TestCase):
    requires_symlinks = unittest.skipUnless(install.symlinks_supported(), "symlink creation is not permitted here")

    def test_symlink_fallback_installs_copies(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            specs = install.resolve_harnesses(["claude"], home, "user")
            with mock.patch.object(install, "symlinks_supported", return_value=False):
                plan = install.build_plan(specs, "user", home, None)
                kinds = {item.kind for item in plan}
                self.assertNotIn("symlink_file", kinds)
                self.assertNotIn("symlink_dir", kinds)
                self.assertEqual(install.main(["--harness", "claude", "--home", str(home)]), 0)
                self.assertEqual(install.main(["--harness", "claude", "--home", str(home), "--check"]), 0)

                installed = home / ".claude/CLAUDE.md"
                self.assertTrue(installed.is_file() and not installed.is_symlink())
                self.assertEqual(installed.read_bytes(), (REPO_ROOT / "contract/AGENTS.md").read_bytes())
                self.assertFalse((home / ".claude/skills/agents-contract").is_symlink())
                self.assertEqual(install.main(["--harness", "claude", "--home", str(home), "--uninstall"]), 0)
                self.assertFalse(installed.exists())

    @requires_symlinks
    def test_capability_change_keeps_ownership_and_reinstalls(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            self.assertEqual(install.main(["--harness", "claude", "--home", str(home)]), 0)
            link = home / ".claude/CLAUDE.md"
            self.assertTrue(link.is_symlink())

            with mock.patch.object(install, "symlinks_supported", return_value=False):
                self.assertEqual(install.main(["--harness", "claude", "--home", str(home)]), 0)
                self.assertTrue(link.is_file() and not link.is_symlink())
                self.assertEqual(install.main(["--harness", "claude", "--home", str(home), "--check"]), 0)
                self.assertEqual(install.main(["--harness", "claude", "--home", str(home), "--uninstall"]), 0)
            self.assertFalse(link.exists())

        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            with mock.patch.object(install, "symlinks_supported", return_value=False):
                self.assertEqual(install.main(["--harness", "claude", "--home", str(home)]), 0)
            self.assertEqual(install.main(["--harness", "claude", "--home", str(home)]), 0)
            self.assertTrue((home / ".claude/CLAUDE.md").is_symlink())
            self.assertEqual(install.main(["--harness", "claude", "--home", str(home), "--uninstall"]), 0)
            self.assertFalse((home / ".claude/CLAUDE.md").exists())

    @requires_symlinks
    def test_all_harnesses_user_install_check_and_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            self.assertEqual(install.main(["--harness", "all", "--home", str(home)]), 0)
            self.assertEqual(install.main(["--harness", "all", "--home", str(home), "--check"]), 0)

            # Claude Code: ~/.claude/CLAUDE.md + disallowedTools on read-only agents
            self.assertTrue((home / ".claude/CLAUDE.md").is_symlink())
            self.assertFalse((home / ".claude/AGENTS.md").exists())
            claude_rev = (home / ".claude/agents/reviewer.md").read_text(encoding="utf-8")
            self.assertIn("tools: Read, Grep, Glob, Bash", claude_rev)
            self.assertIn("disallowedTools: Write, Edit, NotebookEdit", claude_rev)

            # Command Code: snake_case tools + disallowedTools + central ~/.agents/skills
            cc_rev = (home / ".commandcode/agents/reviewer.md").read_text(encoding="utf-8")
            self.assertIn("tools: read_file, read_directory, grep, glob, shell_command", cc_rev)
            self.assertIn("disallowedTools: edit_file, write_file", cc_rev)
            cc_bld = (home / ".commandcode/agents/builder.md").read_text(encoding="utf-8")
            self.assertIn("edit_file, write_file", cc_bld)
            self.assertFalse((home / ".commandcode/skills").exists())

            # Shared skills deduplicated into ~/.agents/skills for codex, opencode, commandcode, grok
            self.assertTrue((home / ".agents/skills/agents-contract").is_symlink())
            self.assertFalse((home / ".codex/skills").exists())
            self.assertFalse((home / ".grok/skills").exists())

            # agy & grok companions
            self.assertTrue((home / ".gemini/config/GEMINI.md").is_symlink())
            self.assertTrue((home / ".grok/rules/review.md").is_symlink())

            # fx: copy mode (no symlinks) + bytecode-cache skip + hardened agent profiles
            fx_agents = home / ".fx/AGENTS.md"
            fx_skill = home / ".fx/skills/agents-contract"
            self.assertTrue(fx_agents.is_file() and not fx_agents.is_symlink())
            self.assertTrue(fx_skill.is_dir() and not fx_skill.is_symlink())

            fx_rev_profile = json.loads((home / ".fx/agents/reviewer/profile.json").read_text(encoding="utf-8"))
            self.assertEqual(fx_rev_profile["prompt"], "append")
            self.assertEqual(fx_rev_profile["mcp_servers"], [])
            self.assertIn("read_file", fx_rev_profile["tools"])
            self.assertNotIn("write_file", fx_rev_profile["tools"])
            self.assertNotIn("edit_file", fx_rev_profile["tools"])
            self.assertTrue((home / ".fx/agents/reviewer/prompt.md").is_file())

            fx_bld_profile = json.loads((home / ".fx/agents/builder/profile.json").read_text(encoding="utf-8"))
            self.assertIn("write_file", fx_bld_profile["tools"])
            self.assertIn("edit_file", fx_bld_profile["tools"])
            self.assertIn("skill", fx_bld_profile["tools"])
            self.assertNotIn("mcp_servers", fx_bld_profile)

            pycache = fx_skill / "__pycache__"
            pycache.mkdir()
            (pycache / "junk.pyc").write_bytes(b"\x00\xff")
            self.assertEqual(install.main(["--harness", "fx", "--home", str(home), "--check"]), 0)

            # Grok read-only agents
            grok_rev = (home / ".grok/agents/reviewer.md").read_text(encoding="utf-8")
            self.assertIn("readonly: true", grok_rev)
            self.assertIn("disallowedTools:", grok_rev)
            self.assertIn("write_file", grok_rev)

            # Codex TOML agents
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

            # Uninstall cleans up everything including fx profile dirs, while keeping harness root dirs intact
            self.assertEqual(install.main(["--harness", "all", "--home", str(home), "--uninstall"]), 0)
            self.assertFalse((home / ".claude/CLAUDE.md").exists())
            self.assertTrue((home / ".claude").is_dir())
            self.assertFalse(fx_agents.exists())
            self.assertFalse((home / ".fx/agents/reviewer").exists())
            self.assertTrue((home / ".fx/agents").is_dir())
            self.assertFalse((home / ".codex/agents/reviewer.toml").exists())

    def test_opencode2_permissions_never_override_global_safety_rules(self) -> None:
        for harness in ("codex", "opencode", "commandcode", "grok"):
            with self.subTest(harness=harness), tempfile.TemporaryDirectory() as raw:
                home = Path(raw)
                self.assertEqual(install.main(["--harness", harness, "--home", str(home)]), 0)
                shared = home / ".agents/skills/agents-contract"
                self.assertTrue((shared / "SKILL.md").is_file())
                self.assertFalse((home / f".{harness}/skills").exists())
                if harness == "opencode":
                    rev = (home / ".config/opencode/agents/reviewer.md").read_text(encoding="utf-8")
                    self.assertNotIn("name:", rev)
                    self.assertNotIn("\npermission:\n", rev)
                    self.assertNotIn("effect: allow", rev)
                    self.assertNotIn("action: bash", rev)
                    self.assertNotIn("action: task", rev)
                    self.assertIn("mode: subagent", rev)
                    self.assertIn("  - action: edit\n    resource: \"*\"\n    effect: deny\n", rev)
                    self.assertIn("  - action: subagent\n    resource: \"*\"\n    effect: deny\n", rev)

                    bld = (home / ".config/opencode/agents/builder.md").read_text(encoding="utf-8")
                    self.assertNotIn("name:", bld)
                    self.assertNotIn("permissions:", bld)
                    self.assertNotIn("effect: allow", bld)
                    self.assertIn("mode: subagent", bld)

    def test_project_uninstall_never_deletes_project_root(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            proj = Path(raw) / "proj"
            proj.mkdir()
            self.assertEqual(
                install.main(["--harness", "agy", "--scope", "project", "--root", str(proj)]),
                0,
            )
            self.assertEqual(
                install.main(["--harness", "agy", "--scope", "project", "--root", str(proj), "--uninstall"]),
                0,
            )
            self.assertTrue(proj.is_dir())
            self.assertFalse((proj / "AGENTS.md").exists())

    def test_missing_project_root_refused(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            missing = Path(raw) / "does-not-exist"
            rc = install.main(["--harness", "claude", "--scope", "project", "--root", str(missing)])
            self.assertEqual(rc, 1)
            self.assertFalse(missing.exists())

    @requires_symlinks
    def test_prune_legacy_handles_symlinks_and_non_symlink_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            # Symlinked legacy companion + pre-rename skill
            (home / ".claude/skills").mkdir(parents=True)
            old_link = home / ".claude/RTK.md"
            old_link.symlink_to(REPO_ROOT / "contract/RTK.md")
            old_skill = home / ".claude/skills/agent-teams"
            old_skill.symlink_to(REPO_ROOT / ".agents/skills/agent-teams")

            # Non-symlink legacy rendered agent + fx copy
            (home / ".codex/agents").mkdir(parents=True)
            old_rf = home / ".codex/agents/review-finder.toml"
            old_rf.write_text("name = \"review-finder\"\n", encoding="utf-8")
            (home / ".fx/skills/agent-teams-contract").mkdir(parents=True)
            (home / ".fx/skills/agent-teams-contract/SKILL.md").write_text("old\n", encoding="utf-8")

            # Without --force: prunes owned symlinks, skips non-symlink legacy artifacts safely
            self.assertEqual(
                install.main(["--harness", "claude,codex,fx", "--home", str(home), "--prune-legacy"]),
                0,
            )
            self.assertFalse(os.path.lexists(old_link))
            self.assertFalse(os.path.lexists(old_skill))
            self.assertTrue(old_rf.exists())
            self.assertTrue((home / ".fx/skills/agent-teams-contract").exists())

            # With --force: prunes non-symlink legacy artifacts too
            self.assertEqual(
                install.main(
                    ["--harness", "claude,codex,fx", "--home", str(home), "--prune-legacy", "--force"]
                ),
                0,
            )
            self.assertFalse(old_rf.exists())
            self.assertFalse((home / ".fx/skills/agent-teams-contract").exists())

    @requires_symlinks
    def test_symlink_loop_is_conflict_not_crash(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            (home / ".claude").mkdir()
            loop_a = home / ".claude/CLAUDE.md"
            loop_b = home / ".claude/loop_b"
            loop_a.symlink_to(loop_b)
            loop_b.symlink_to(loop_a)

            self.assertEqual(install.main(["--harness", "claude", "--home", str(home)]), 1)
            self.assertEqual(install.main(["--harness", "claude", "--home", str(home), "--force"]), 0)
            self.assertTrue((home / ".claude/CLAUDE.md").is_symlink())

    def test_list_detect_and_unknown_harness(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            (home / ".grok").mkdir()
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(install.main(["--list-harnesses"]), 0)
            self.assertEqual(out.getvalue().split(), list(install.HARNESSES))

            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(install.main(["--detect", "--home", str(home)]), 0)
            self.assertIn("grok", out.getvalue())

            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(install.main(["--harness", "nope", "--home", str(home)]), 2)

    def test_auto_installs_central_skills_on_empty_machine(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            with mock.patch.object(install.shutil, "which", return_value=None):
                self.assertEqual(install.main(["--harness", "auto", "--home", str(home)]), 0)
            self.assertTrue((home / ".agents/skills/agents-contract/SKILL.md").is_file())

    def test_unquote_preserves_trailing_apostrophe(self) -> None:
        self.assertEqual(install._unquote("Check users' input'"), "Check users' input'")
        self.assertEqual(install._unquote('"quoted text"'), "quoted text")
        self.assertEqual(install._unquote("'single quoted'"), "single quoted")

    def test_claude_project_scope_copies_claude_skills_and_memory(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            proj = Path(raw) / "proj"
            proj.mkdir()
            self.assertEqual(
                install.main(["--harness", "claude", "--scope", "project", "--root", str(proj)]),
                0,
            )
            self.assertTrue((proj / "CLAUDE.md").is_file())
            self.assertTrue((proj / ".claude/skills/agents-contract/SKILL.md").is_file())
            self.assertTrue((proj / ".agents/skills/agents-contract/SKILL.md").is_file())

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

    @requires_symlinks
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

    @requires_symlinks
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

    def test_check_refuses_uninstall(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            self.assertEqual(install.main(["--harness", "claude", "--home", str(home)]), 0)
            installed = home / ".claude/CLAUDE.md"
            self.assertTrue(os.path.lexists(installed))
            rc = install.main(["--harness", "claude", "--home", str(home), "--check", "--uninstall"])
            self.assertEqual(rc, 2)
            self.assertTrue(os.path.lexists(installed))

    def test_uninstall_prunes_legacy_when_requested(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            legacy = home / ".claude/RTK.md"
            legacy.parent.mkdir(parents=True)
            legacy.write_text("legacy\n", encoding="utf-8")
            self.assertEqual(install.main(["--harness", "claude", "--home", str(home)]), 0)
            self.assertEqual(
                install.main(
                    ["--harness", "claude", "--home", str(home), "--uninstall", "--prune-legacy", "--force"]
                ),
                0,
            )
            self.assertFalse(legacy.exists())
            self.assertFalse((home / ".claude/CLAUDE.md").exists())

    def test_non_directory_parent_is_clean_conflict_then_forced(self) -> None:
        for harness, blocker in (("claude", ".claude/skills"), ("fx", ".fx/skills")):
            with self.subTest(harness=harness), tempfile.TemporaryDirectory() as raw:
                home = Path(raw)
                (home / blocker).parent.mkdir(parents=True)
                (home / blocker).write_bytes(b"not a directory\n")

                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr):
                    self.assertEqual(install.main(["--harness", harness, "--home", str(home)]), 1)
                self.assertIn("conflict", stderr.getvalue())
                self.assertTrue((home / blocker).is_file())
                self.assertFalse((home / blocker).parent.joinpath("CLAUDE.md").exists())
                self.assertEqual(install.main(["--harness", harness, "--home", str(home), "--check"]), 1)

                self.assertEqual(install.main(["--harness", harness, "--home", str(home), "--force"]), 0)
                self.assertTrue((home / blocker / "agents-contract/SKILL.md").is_file())
                self.assertEqual(install.main(["--harness", harness, "--home", str(home), "--check"]), 0)

    def test_home_must_be_a_directory(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home_file = Path(raw) / "home-file"
            home_file.write_text("x\n", encoding="utf-8")
            self.assertEqual(install.main(["--harness", "claude", "--home", str(home_file)]), 2)
            self.assertTrue(home_file.is_file())

    def test_project_root_file_refused(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw) / "root-file"
            root.write_text("x\n", encoding="utf-8")
            self.assertEqual(
                install.main(["--harness", "claude", "--scope", "project", "--root", str(root)]),
                1,
            )
            self.assertTrue(root.is_file())

    def test_dry_run_previews_remaining_plan_despite_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            memory = home / ".claude/CLAUDE.md"
            memory.parent.mkdir(parents=True)
            memory.write_text("my own memory\n", encoding="utf-8")

            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                rc = install.main(["--harness", "claude", "--home", str(home), "--dry-run"])
            self.assertEqual(rc, 1)
            self.assertIn("would install", out.getvalue())
            self.assertIn("loop.md", out.getvalue())
            self.assertNotIn("CLAUDE.md", out.getvalue())
            self.assertEqual(memory.read_text(encoding="utf-8"), "my own memory\n")

    def test_project_junction_escape_refused(self) -> None:
        if os.name != "nt":
            self.skipTest("junctions are Windows-only")
        with tempfile.TemporaryDirectory() as raw:
            outside = Path(raw) / "outside"
            proj = Path(raw) / "proj"
            outside.mkdir()
            proj.mkdir()
            link = proj / ".claude"
            if not make_junction(link, outside):
                self.skipTest("junction creation is not permitted here")
            try:
                self.assertEqual(
                    install.main(
                        ["--harness", "claude", "--scope", "project", "--root", str(proj), "--force"]
                    ),
                    1,
                )
                self.assertEqual(list(outside.rglob("*")), [])
            finally:
                if getattr(link, "is_junction", lambda: False)():
                    os.rmdir(link)

    def test_force_replaces_destination_junction_without_touching_target(self) -> None:
        if os.name != "nt":
            self.skipTest("junctions are Windows-only")
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw) / "home"
            target = Path(raw) / "target"
            (home / ".fx/skills").mkdir(parents=True)
            target.mkdir()
            (target / "keep.txt").write_text("keep\n", encoding="utf-8")
            link = home / ".fx/skills/agents-contract"
            if not make_junction(link, target):
                self.skipTest("junction creation is not permitted here")
            try:
                self.assertEqual(install.main(["--harness", "fx", "--home", str(home), "--force"]), 0)
                self.assertTrue((home / ".fx/skills/agents-contract/SKILL.md").is_file())
                self.assertEqual(sorted(p.name for p in target.iterdir()), ["keep.txt"])
            finally:
                if getattr(link, "is_junction", lambda: False)():
                    os.rmdir(link)

    def test_force_replaces_dangling_destination_junction(self) -> None:
        if os.name != "nt":
            self.skipTest("junctions are Windows-only")
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw) / "home"
            target = Path(raw) / "target"
            (home / ".fx/skills").mkdir(parents=True)
            target.mkdir()
            link = home / ".fx/skills/agents-contract"
            if not make_junction(link, target):
                self.skipTest("junction creation is not permitted here")
            target.rmdir()
            try:
                self.assertEqual(install.main(["--harness", "fx", "--home", str(home), "--force"]), 0)
                self.assertTrue((link / "SKILL.md").is_file())
                self.assertFalse(getattr(link, "is_junction", lambda: False)())
            finally:
                if getattr(link, "is_junction", lambda: False)():
                    os.rmdir(link)

    def test_tree_snapshot_skips_reparse_points(self) -> None:
        if os.name != "nt":
            self.skipTest("junctions are Windows-only")
        with tempfile.TemporaryDirectory() as raw:
            src = Path(raw) / "src"
            outside = Path(raw) / "outside"
            src.mkdir()
            outside.mkdir()
            (src / "a.md").write_text("a\n", encoding="utf-8")
            (outside / "secret.md").write_text("secret\n", encoding="utf-8")
            link = src / "linked"
            if not make_junction(link, outside):
                self.skipTest("junction creation is not permitted here")
            try:
                snap = install._tree_snapshot(src)
                self.assertIn("a.md", snap)
                self.assertFalse(any(key.startswith("linked/") for key in snap))
            finally:
                if getattr(link, "is_junction", lambda: False)():
                    os.rmdir(link)

    def test_command_code_detection_uses_cli_names(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            for binary in ("command-code", "commandcode", "cmdc"):
                with self.subTest(binary=binary), mock.patch.object(
                    install.shutil,
                    "which",
                    side_effect=lambda name, target=binary: "/bin/x" if name == target else None,
                ):
                    self.assertIn("commandcode", install.detect_harnesses(home))

    def test_self_install_subdirectory_refused(self) -> None:
        rc = install.main(["--harness", "claude", "--scope", "project", "--root", str(REPO_ROOT / "tests")])
        self.assertEqual(rc, 1)

    @unittest.skipIf(os.name == "nt", "POSIX mode bits")
    def test_installed_modes_follow_umask(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            proj = Path(raw) / "proj"
            proj.mkdir()
            self.assertEqual(
                install.main(["--harness", "claude", "--scope", "project", "--root", str(proj)]),
                0,
            )
            mask = os.umask(0)
            os.umask(mask)
            self.assertEqual(stat.S_IMODE((proj / "AGENTS.md").stat().st_mode), 0o666 & ~mask)
            self.assertEqual(
                stat.S_IMODE((proj / ".claude/skills/agents-contract").stat().st_mode), 0o777 & ~mask
            )

    def test_check_detects_installed_drift(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw)
            self.assertEqual(install.main(["--harness", "claude", "--home", str(home)]), 0)
            memory = home / ".claude/CLAUDE.md"
            self.assertTrue(os.path.lexists(memory))
            memory.unlink()
            memory.write_text("drifted\n", encoding="utf-8")
            self.assertEqual(install.main(["--harness", "claude", "--home", str(home), "--check"]), 1)


if __name__ == "__main__":
    unittest.main()
