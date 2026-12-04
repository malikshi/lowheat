"""test_install.py — Tests for the per-harness contract installer.

exports: class ConflictGuardTestCase | class DryRunTestCase | class GrokRulesTestCase | class InstallerTestCase | class MirrorTestCase | class ProjectScopeTestCase | class UninstallTestCase
used_by: none
rules:   Load install.py by file path — the repo root is not a package. Every case runs against a temporary home or root so a test never rewrites real harness configs, and every emitted link must resolve to the contract source or the skill source. The contract is thin and names companions by filename, so the cases assert those files ship beside it and no `@` import is required. Directory comparisons ignore Python bytecode caches. Sync and `--check` coverage verifies all 8 contract mirrors, sibling skill companions, Claude plugin agent renders, and 1-level nested YAML frontmatter validation. Uninstall coverage verifies owned-path removal, user-state preservation in both scopes, and ownership decisions made before any shared link is removed.
agent:   gemini-4-neon | google | 2026-11-27 | eec2bc8a-0dbb-4284-b7f1-f972f688df68 | verified all 4 canonical agents (RO/RW) and all 4 repo skills install across harnesses
agent:   gemini-4-carbon | google | 2026-11-27 | 9ec49824-9829-4aa5-b278-4928d5702b9c | added skill manifest frontmatter validation tests
agent:   gemini-4-neon | google | 2026-12-03 | bcc23aea-cf9e-4fae-9fa3-93db28d164e6 | covered 8-file contract mirrors, sync_skill_companions, sync_plugin_agents, nested YAML frontmatter, stale plugin-agent --check, and non-UTF-8 target handling
agent:   unknown | unknown | 2026-12-04 | unknown | covered user and project uninstall ownership, copied-tree guards, dry runs, and boundary refusal
agent:   unknown | unknown | 2026-12-04 | unknown | covered legacy skill chains that point through the shared central link
message: Kept above the 800-line soft ceiling as one cohesive installer test suite until suite reorganization.
"""

from __future__ import annotations

import importlib
import io
import contextlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

install = importlib.import_module("install")


class InstallerTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.home, ignore_errors=True))

    def test_same_tree_ignores_python_bytecode(self) -> None:
        left = self.home / "left"
        right = self.home / "right"
        for root in (left, right):
            root.mkdir()
            (root / "sample.py").write_text("value = 1\n", encoding="utf-8")
        (left / "__pycache__").mkdir()
        (left / "__pycache__" / "sample.cpython-311.pyc").write_bytes(b"cache")
        self.assertTrue(install._same_tree(left, right))

    def test_claude_gets_a_link_for_each_memory_filename_it_reads(self) -> None:
        plans = install.plan_harnesses(self.home)
        links = plans["claude"].links

        self.assertIn(self.home / ".claude" / "AGENTS.md", links)
        self.assertIn(self.home / ".claude" / "CLAUDE.md", links)

    def test_user_scope_links_every_companion_beside_the_contract(self) -> None:
        plans = install.plan_harnesses(self.home)

        for harness in ("claude", "commandcode"):
            with self.subTest(harness=harness):
                base = self.home / install.HOME_DIR[harness]
                for name in install.COMPANIONS:
                    self.assertEqual(
                        install.CONTRACT_DIR / name, plans[harness].links[base / name]
                    )

    def test_user_scope_links_the_skill_into_each_capable_harness(self) -> None:
        plans = install.plan_harnesses(self.home)

        for spec in install.SPECS:
            if not spec.global_install or not spec.skill_dir:
                continue
            for skill in install.SKILL_DIRS:
                with self.subTest(harness=spec.name, skill=skill.name):
                    base = self.home / spec.config_dir
                    target = base / spec.skill_dir / skill.name
                    if spec.copy_skill:
                        self.assertEqual(skill, plans[spec.name].dirs[target])
                    else:
                        self.assertEqual(skill, plans[spec.name].links[target])

    def test_codex_opencode_factory_kilo_pi_and_cline_get_contracts(self) -> None:
        plans = install.plan_harnesses(self.home)

        for harness in ("codex", "opencode", "factory", "kilo", "pi", "cline"):
            with self.subTest(harness=harness):
                base = self.home / install.HOME_DIR[harness]
                self.assertEqual(
                    install.CONTRACT_DIR / "AGENTS.md", plans[harness].links[base / "AGENTS.md"]
                )

    def test_gemini_uses_gemini_md(self) -> None:
        plan = install.plan_harnesses(self.home)["gemini"]
        base = self.home / ".gemini"

        self.assertEqual(install.CONTRACT_DIR / "AGENTS.md", plan.links[base / "GEMINI.md"])
        self.assertNotIn(base / "AGENTS.md", plan.links)

    def test_agy_reads_both_rule_names_under_its_shared_config_dir(self) -> None:
        plan = install.plan_harnesses(self.home)["agy"]
        base = self.home / ".gemini" / "config"

        for name in ("AGENTS.md", "GEMINI.md"):
            with self.subTest(name=name):
                self.assertEqual(install.CONTRACT_DIR / "AGENTS.md", plan.links[base / name])
        self.assertEqual(
            install.SKILLS_DIR / "agents-contract", plan.links[base / "skills" / "agents-contract"]
        )
        self.assertNotIn(self.home / ".gemini" / "GEMINI.md", plan.links)

    def test_gemini_crush_and_qwen_use_their_aliases(self) -> None:
        plans = install.plan_harnesses(self.home)

        for harness, alias in (
            ("gemini", "GEMINI.md"),
            ("crush", "CRUSH.md"),
            ("qwen", "QWEN.md"),
        ):
            with self.subTest(harness=harness):
                base = self.home / install.HOME_DIR[harness]
                self.assertEqual(
                    install.CONTRACT_DIR / "AGENTS.md", plans[harness].links[base / alias]
                )
                self.assertNotIn(base / "AGENTS.md", plans[harness].links)

    def test_aider_gets_global_config_and_project_alias(self) -> None:
        user = install.plan_harnesses(self.home)["aider"]
        project = install.plan_project(self.home)["aider"]

        self.assertEqual(
            install.CONTRACT_DIR / "aider.conf.yml",
            user.links[self.home / ".aider.conf.yml"],
        )
        self.assertEqual(
            install.CONTRACT_DIR / "AGENTS.md",
            project.links[self.home / "CONVENTIONS.md"],
        )
        self.assertEqual(
            install.CONTRACT_DIR / "aider.conf.yml",
            project.links[self.home / ".aider.conf.yml"],
        )

    def test_continue_writes_a_project_rule(self) -> None:
        project = install.plan_project(self.home)["continue"]

        self.assertEqual(
            install.CONTRACT_DIR / "continue.md",
            project.links[self.home / ".continue/rules/agents-contract.md"],
        )
        self.assertNotIn("continue", install.plan_harnesses(self.home))

    def test_named_harnesses_map_to_their_global_surfaces(self) -> None:
        plans = install.plan_harnesses(self.home)
        cases = {
            "fx": self.home / ".fx" / "AGENTS.md",
            "hermes": self.home / ".hermes" / "skills" / "agents-contract",
            "claw": self.home / ".openclaw" / "workspace" / "AGENTS.md",
            "jcode": self.home / "AGENTS.md",
            "omp": self.home / ".omp" / "agent" / "AGENTS.md",
            "forge": self.home / "forge" / "AGENTS.md",
            "smelt": self.home / ".config" / "smelt" / "AGENTS.md",
            "codewhale": self.home / ".codewhale" / "skills" / "agents-contract",
            "copilot": self.home / ".copilot" / "copilot-instructions.md",
        }

        for harness, target in cases.items():
            with self.subTest(harness=harness):
                self.assertIn(target, plans[harness].links)

        self.assertIn(
            self.home / ".jcode" / "skills" / "agents-contract",
            plans["jcode"].links,
        )
        self.assertIn(
            self.home / "forge" / "skills" / "agents-contract",
            plans["forge"].links,
        )
        self.assertTrue(plans["fx"].copy)
        self.assertIn(
            self.home / ".fx" / "skills" / "agents-contract",
            plans["fx"].dirs,
        )

    def test_user_scope_writes_review_agents_into_each_agent_dir(self) -> None:
        plans = install.plan_harnesses(self.home)
        cases = {
            "claude": (".claude", "agents", ".md"),
            "codex": (".codex", "agents", ".toml"),
            "commandcode": (".commandcode", "agents", ".md"),
            "grok": (".grok", "agents", ".md"),
            "factory": (".factory", "droids", ".md"),
            "opencode": (".config/opencode", "agents", ".md"),
            "gemini": (".gemini", "agents", ".md"),
        }

        for harness, (config, agent_dir, suffix) in cases.items():
            for stem in ("reviewer", "review-finder", "auditor", "builder"):
                with self.subTest(harness=harness, agent=stem):
                    target = self.home / config / agent_dir / f"{stem}{suffix}"
                    self.assertIn(target, plans[harness].files)
                    self.assertIn("name", plans[harness].files[target])
        self.assertIn(
            "Edit, Write",
            plans["claude"].files[self.home / ".claude" / "agents" / "builder.md"],
        )
        self.assertNotIn(
            "Edit",
            plans["claude"].files[self.home / ".claude" / "agents" / "auditor.md"],
        )
        self.assertEqual({}, plans["pi"].files)
        self.assertEqual({}, plans["aider"].files)

    def test_install_writes_the_agents_and_a_rerun_reports_unchanged(self) -> None:
        install.main(["--home", str(self.home), "--harness", "claude"])
        agent = self.home / ".claude" / "agents" / "reviewer.md"

        self.assertTrue(agent.is_file())
        self.assertFalse(agent.is_symlink())
        self.assertIn("tools: Bash", agent.read_text(encoding="utf-8"))
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = install.main(["--home", str(self.home), "--harness", "claude", "--check"])
        self.assertEqual(0, code, stdout.getvalue())

    def test_a_locally_edited_agent_file_is_refused_without_force(self) -> None:
        agent = self.home / ".claude" / "agents" / "reviewer.md"
        agent.parent.mkdir(parents=True)
        agent.write_text("MY OWN AGENT\n", encoding="utf-8")

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("claude",), install.CONTRACT_DIR
        )

        self.assertIn(agent, conflicts)
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = install.main(["--home", str(self.home), "--harness", "claude"])
        self.assertEqual(1, code)
        self.assertIn("refusing to overwrite", stderr.getvalue())
        self.assertIn("upgrades without --force", stderr.getvalue())
        self.assertEqual("MY OWN AGENT\n", agent.read_text(encoding="utf-8"))

        install.main(["--home", str(self.home), "--harness", "claude", "--force"])
        self.assertIn("independent code reviewer", agent.read_text(encoding="utf-8"))

    def test_a_prior_release_agent_render_upgrades_without_force(self) -> None:
        current = install.render_agent(install.AGENTS_DIR / "reviewer.md", "grok")
        body = current.split("---", 2)[2]
        stale_header = (
            "---\n"
            "name: reviewer\n"
            "description: Independent ship-gate review of a finished change.\n"
            "readonly: true\n"
            "tools: shell_command, read_file, grep, glob\n"
            "---"
        )
        agent = self.home / ".grok" / "agents" / "reviewer.md"
        agent.parent.mkdir(parents=True)
        agent.write_text(stale_header + body, encoding="utf-8")

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("grok",), install.CONTRACT_DIR
        )

        self.assertNotIn(agent, conflicts)
        with contextlib.redirect_stdout(io.StringIO()):
            code = install.main(["--home", str(self.home), "--harness", "grok"])
        self.assertEqual(0, code)
        self.assertIn("disallowedTools:", agent.read_text(encoding="utf-8"))

    def test_an_agent_file_with_a_users_own_header_key_is_still_refused(self) -> None:
        current = install.render_agent(install.AGENTS_DIR / "reviewer.md", "claude")
        body = current.split("---", 2)[2]
        custom = (
            "---\n"
            "name: reviewer\n"
            "description: my tuned reviewer\n"
            "model: claude-opus-4-8\n"
            "tools: Read\n"
            "---"
        )
        agent = self.home / ".claude" / "agents" / "reviewer.md"
        agent.parent.mkdir(parents=True)
        agent.write_text(custom + body, encoding="utf-8")

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("claude",), install.CONTRACT_DIR
        )

        self.assertIn(agent, conflicts)

    def test_an_agent_body_the_user_edited_is_still_refused(self) -> None:
        current = install.render_agent(install.AGENTS_DIR / "reviewer.md", "claude")
        edited = current.replace("You are an independent code reviewer.", "You are MY reviewer.")
        agent = self.home / ".claude" / "agents" / "reviewer.md"
        agent.parent.mkdir(parents=True)
        agent.write_text(edited, encoding="utf-8")

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("claude",), install.CONTRACT_DIR
        )

        self.assertIn(agent, conflicts)

    def test_stale_agent_bytes_are_reported_by_check(self) -> None:
        install.main(["--home", str(self.home), "--harness", "claude"])
        agent = self.home / ".claude" / "agents" / "review-finder.md"
        agent.write_text("STALE\n", encoding="utf-8")

        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            code = install.main(["--home", str(self.home), "--harness", "claude", "--check"])

        self.assertEqual(1, code)
        self.assertIn("stale", stderr.getvalue())

    def test_check_reports_stale_plugin_agents_without_rewriting(self) -> None:
        plugin_agents = self.home / "plugin-agents"
        with mock.patch.object(install, "PLUGIN_AGENTS_DIR", plugin_agents):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(0, install.main(["--home", str(self.home), "--harness", "claude"]))
                self.assertEqual(
                    0,
                    install.main(["--home", str(self.home), "--harness", "claude", "--check"]),
                )
            drifted = plugin_agents / "reviewer.md"
            drifted.write_text("DRIFTED PLUGIN AGENT\n", encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
                code = install.main(["--home", str(self.home), "--harness", "claude", "--check"])

        self.assertEqual(1, code)
        self.assertIn("stale", stderr.getvalue())
        self.assertIn("plugin-agents", stderr.getvalue())
        self.assertEqual("DRIFTED PLUGIN AGENT\n", drifted.read_text(encoding="utf-8"))

    def test_project_scope_does_not_assume_a_project_agent_dir(self) -> None:
        plans = install.plan_project(self.home)

        for plan in plans.values():
            self.assertEqual({}, plan.files, plan.harness)

        user_plans = install.plan_harnesses(self.home)
        for spec in install.SPECS:
            plan = user_plans.get(spec.name)
            if plan is None:
                self.assertFalse(spec.global_install, spec.name)
                continue
            if not spec.agent_dir:
                self.assertEqual({}, plan.files, spec.name)
                continue
            self.assertEqual(
                {"auditor", "builder", "review-finder", "reviewer"},
                {path.stem for path in plan.files},
                spec.name,
            )

    def test_a_harness_without_an_agent_dir_still_ships_the_role_bodies(self) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            install.main(["--home", str(self.home)])

        for name in ("pi", "cline", "agy", "fx"):
            spec = install.SPEC_BY_NAME[name]
            self.assertIsNone(spec.agent_dir, name)
            references = (
                self.home / spec.config_dir / (spec.skill_dir or "skills")
                / "agent-teams-contract" / "references"
            )
            with self.subTest(harness=name):
                for source in sorted(install.AGENTS_DIR.glob("*.md")):
                    target = references / source.name
                    self.assertTrue(target.is_file(), target)
                    self.assertEqual(source.read_bytes(), target.read_bytes())

    def test_a_users_symlink_at_a_written_target_is_refused_not_repointed(self) -> None:
        mine = self.home / "mine-reviewer.md"
        mine.write_text("MY OWN REVIEWER\n", encoding="utf-8")
        agent = self.home / ".claude" / "agents" / "reviewer.md"
        agent.parent.mkdir(parents=True)
        agent.symlink_to(mine)

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("claude",), install.CONTRACT_DIR
        )

        self.assertIn(agent, conflicts)
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = install.main(["--home", str(self.home), "--harness", "claude"])
        self.assertEqual(1, code)
        self.assertIn("refusing to overwrite", stderr.getvalue())
        self.assertTrue(agent.is_symlink())
        self.assertEqual("MY OWN REVIEWER\n", mine.read_text(encoding="utf-8"))

        install.main(["--home", str(self.home), "--harness", "claude", "--force"])
        self.assertFalse(agent.is_symlink())
        self.assertEqual("MY OWN REVIEWER\n", mine.read_text(encoding="utf-8"))

    def test_a_users_symlink_at_a_copy_written_target_is_refused(self) -> None:
        mine = self.home / "mine-agents.md"
        mine.write_text("MY OWN AGENTS\n", encoding="utf-8")
        fx_agents = self.home / ".fx" / "AGENTS.md"
        fx_agents.parent.mkdir(parents=True)
        fx_agents.symlink_to(mine)
        skill_target = self.home / "my-own-skill"
        skill_target.mkdir()
        fx_skill = self.home / ".fx" / "skills" / install.SKILL_DIR.name
        fx_skill.parent.mkdir(parents=True)
        fx_skill.symlink_to(skill_target)

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("fx",), install.CONTRACT_DIR
        )

        self.assertIn(fx_agents, conflicts)
        self.assertIn(fx_skill, conflicts)
        self.assertTrue(fx_agents.is_symlink())
        self.assertTrue(fx_skill.is_symlink())

    def test_a_dangling_users_symlink_at_a_copied_tree_is_refused(self) -> None:
        fx_skill = self.home / ".fx" / "skills" / install.SKILL_DIR.name
        fx_skill.parent.mkdir(parents=True)
        fx_skill.symlink_to(self.home / "gone")

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("fx",), install.CONTRACT_DIR
        )

        self.assertIn(fx_skill, conflicts)
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = install.main(["--home", str(self.home), "--harness", "fx"])
        self.assertEqual(1, code)
        self.assertTrue(fx_skill.is_symlink())

    def test_a_dangling_owned_symlink_is_repointed_without_force(self) -> None:
        skill = self.home / ".claude" / "skills" / install.SKILL_DIR.name
        skill.parent.mkdir(parents=True)
        skill.symlink_to(self.home / "gone")

        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = install.main(["--home", str(self.home), "--harness", "claude"])

        self.assertEqual(0, code)
        self.assertTrue(skill.is_symlink())
        self.assertEqual(install.SKILL_DIR, skill.resolve())

    def test_a_users_symlink_at_a_project_target_is_refused(self) -> None:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        mine = root / "shared-agents.md"
        mine.write_text("SHARED\n", encoding="utf-8")
        (root / "AGENTS.md").symlink_to(mine)

        conflicts = install.find_conflicts(
            install.plan_project(root), ("claude",), install.CONTRACT_DIR
        )

        self.assertIn(root / "AGENTS.md", conflicts)
        code = install.main(["--scope", "project", "--root", str(root), "--harness", "claude"])
        self.assertEqual(1, code)
        self.assertTrue((root / "AGENTS.md").is_symlink())
        self.assertEqual("SHARED\n", mine.read_text(encoding="utf-8"))

    def test_a_link_the_installer_owns_is_still_repointed_without_force(self) -> None:
        install.main(["--home", str(self.home), "--harness", "claude"])
        agents = self.home / ".claude" / "AGENTS.md"
        self.assertTrue(agents.is_symlink())

        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = install.main(["--home", str(self.home), "--harness", "claude"])

        self.assertEqual(0, code)
        self.assertNotIn("refusing", stdout.getvalue())
        self.assertTrue(agents.is_symlink())

    def test_a_users_symlink_at_a_rules_target_is_refused(self) -> None:
        mine = self.home / "mine-rules.md"
        mine.write_text("MY OWN RULES\n", encoding="utf-8")
        rules = self.home / ".grok" / "rules" / "review.md"
        rules.parent.mkdir(parents=True)
        rules.symlink_to(mine)

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("grok",), install.CONTRACT_DIR
        )

        self.assertIn(rules, conflicts)

    def test_detect_accepts_a_config_directory(self) -> None:
        (self.home / ".config" / "opencode").mkdir(parents=True)
        absent = install.HarnessSpec(
            "absent", ("definitely-not-installed-lowheat",), ".absent", ()
        )

        self.assertTrue(install.detect(install.SPEC_BY_NAME["opencode"], self.home))
        self.assertFalse(install.detect(absent, self.home))

    def test_auto_selects_only_detected_harnesses(self) -> None:
        (self.home / ".gemini").mkdir(parents=True)

        with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(install.shutil, "which", return_value=None):
            code = install.main(
                ["--home", str(self.home), "--harness", "auto"]
            )

        self.assertEqual(0, code)
        self.assertTrue((self.home / ".gemini" / "GEMINI.md").is_symlink())
        self.assertTrue((self.home / ".agents" / "AGENTS.md").is_symlink())
        for skill in install.SKILL_DIRS:
            self.assertTrue((self.home / ".agents" / "skills" / skill.name / "SKILL.md").is_file())
        self.assertFalse((self.home / ".claude").exists())

    def test_central_skill_harnesses_wire_central_agents_skills_on_clean_home(self) -> None:
        for harness in ("opencode", "kilo", "gemini", "claw", "omp", "copilot"):
            clean_home = Path(tempfile.mkdtemp())
            self.addCleanup(lambda p=clean_home: __import__("shutil").rmtree(p, ignore_errors=True))
            with self.subTest(harness=harness), contextlib.redirect_stdout(io.StringIO()):
                code = install.main(["--home", str(clean_home), "--harness", harness])
                self.assertEqual(0, code)
                for skill in install.SKILL_DIRS:
                    target = clean_home / ".agents" / "skills" / skill.name / "SKILL.md"
                    self.assertTrue(target.is_file(), f"{harness} missing {target}")

    def test_auto_with_no_detected_harness_reports_an_error(self) -> None:
        stderr = io.StringIO()
        with mock.patch.object(install, "detect", return_value=False):
            with contextlib.redirect_stderr(stderr):
                code = install.main(["--home", str(self.home), "--harness", "auto"])

        self.assertEqual(1, code)
        self.assertIn("no harness detected", stderr.getvalue())

    def test_user_scope_project_only_harness_reports_and_does_not_install(self) -> None:
        stderr = io.StringIO()
        with mock.patch.object(install, "sync_contract_mirror") as sync:
            with contextlib.redirect_stderr(stderr):
                code = install.main(["--home", str(self.home), "--harness", "cursor"])

        self.assertEqual(0, code)
        self.assertIn("not available in user scope", stderr.getvalue())
        self.assertFalse((self.home / ".cursor").exists())
        sync.assert_not_called()

    def test_list_harnesses_omits_detection_status(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = install.main(["--home", str(self.home), "--list-harnesses"])

        self.assertEqual(0, code)
        self.assertNotIn("detected", stdout.getvalue())
        self.assertNotIn("missing", stdout.getvalue())

    def test_detect_adds_detection_status(self) -> None:
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = install.main(["--home", str(self.home), "--detect"])

        self.assertEqual(0, code)
        self.assertRegex(stdout.getvalue(), r"\b(detected|missing)\b")

    def test_a_missing_home_is_refused_cleanly(self) -> None:
        missing = self.home / "missing-home"
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            code = install.main(["--home", str(missing), "--harness", "claude"])

        self.assertEqual(1, code)
        self.assertIn("does not exist", stderr.getvalue())

    def test_a_file_at_the_home_path_is_refused_cleanly(self) -> None:
        home_file = self.home / "not-a-home"
        home_file.write_text("x\n", encoding="utf-8")
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            code = install.main(["--home", str(home_file), "--harness", "claude"])

        self.assertEqual(1, code)
        self.assertIn("is not a directory", stderr.getvalue())

    def test_a_file_at_a_target_parent_is_reported_not_raised(self) -> None:
        (self.home / ".claude").write_text("not a directory\n", encoding="utf-8")
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            code = install.main(["--home", str(self.home), "--harness", "claude"])

        self.assertEqual(1, code)
        self.assertIn("install:", stderr.getvalue())

    def test_commandcode_gets_agents_md_without_claude_filename(self) -> None:
        plans = install.plan_harnesses(self.home)
        links = plans["commandcode"].links

        self.assertIn(self.home / ".commandcode" / "AGENTS.md", links)
        self.assertNotIn(self.home / ".commandcode" / "CLAUDE.md", links)

    def test_every_user_harness_ships_the_companions_it_names(self) -> None:
        plans = install.plan_harnesses(self.home)

        for harness in ("claude", "commandcode"):
            with self.subTest(harness=harness):
                plan = plans[harness]
                install.apply_plan(plan, install.CONTRACT_DIR, dry_run=False)
                base = self.home / install.HOME_DIR[harness]
                missing = [
                    name for name in install.COMPANIONS if not (base / name).is_file()
                ]
                self.assertEqual([], missing, harness)

    def test_check_with_a_project_only_harness_fails_instead_of_false_clean(self) -> None:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = install.main(["--home", str(self.home), "--harness", "cursor", "--check"])

        self.assertEqual(1, code)
        self.assertIn("no installable surface to check", stderr.getvalue())

    def test_check_detects_a_stale_copied_skill_and_force_refreshes_it(self) -> None:
        install.main(["--home", str(self.home), "--harness", "fx"])
        skill = self.home / ".fx" / "skills" / install.SKILL_DIR.name
        (skill / "SKILL.md").write_text("STALE\n", encoding="utf-8")

        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            code = install.main(["--home", str(self.home), "--harness", "fx", "--check"])
        self.assertEqual(1, code)
        self.assertIn("stale", stderr.getvalue())

        install.main(["--home", str(self.home), "--harness", "fx", "--force"])
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = install.main(["--home", str(self.home), "--harness", "fx", "--check"])
        self.assertEqual(0, code)
        self.assertIn("all selected paths match", stdout.getvalue())

    def test_a_real_skill_directory_is_refused_not_replaced(self) -> None:
        skill = self.home / ".claude" / "skills" / install.SKILL_DIR.name
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("MY OWN SKILL\n", encoding="utf-8")

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("claude",), install.CONTRACT_DIR
        )

        self.assertEqual([skill], conflicts)

    def test_a_directory_at_a_file_target_is_refused(self) -> None:
        agents = self.home / ".claude" / "AGENTS.md"
        agents.mkdir(parents=True)

        conflicts = install.find_conflicts(
            install.plan_harnesses(self.home), ("claude",), install.CONTRACT_DIR
        )

        self.assertEqual([agents], conflicts)

    def test_force_replaces_a_directory_at_a_file_target(self) -> None:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        (root / "AGENTS.md").mkdir()
        (root / "AGENTS.md" / "keep.txt").write_text("mine\n", encoding="utf-8")

        code = install.main(
            ["--scope", "project", "--root", str(root), "--harness", "claude", "--force"]
        )

        self.assertEqual(0, code)
        self.assertTrue((root / "AGENTS.md").is_file())
        self.assertFalse((root / "AGENTS.md").is_symlink())
        self.assertFalse((root / "AGENTS.md" / "keep.txt").exists())

    def test_force_dry_run_leaves_a_directory_target_intact(self) -> None:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        (root / "AGENTS.md").mkdir()

        code = install.main(
            [
                "--scope",
                "project",
                "--root",
                str(root),
                "--harness",
                "claude",
                "--force",
                "--dry-run",
            ]
        )

        self.assertEqual(0, code)
        self.assertTrue((root / "AGENTS.md").is_dir())

    def test_force_replaces_a_real_skill_directory_without_a_backup(self) -> None:
        skill = self.home / ".claude" / "skills" / install.SKILL_DIR.name
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("MY OWN SKILL\n", encoding="utf-8")

        code = install.main(["--home", str(self.home), "--harness", "claude", "--force"])

        self.assertEqual(0, code)
        self.assertTrue(skill.is_symlink())
        self.assertFalse(skill.with_name(skill.name + ".bak").exists())

    def test_every_repo_skill_is_installed_not_just_the_contract_skill(self) -> None:
        real_names = {skill.name for skill in install.SKILL_DIRS}
        self.assertEqual(
            {
                "agents-contract",
                "agent-teams-contract",
                "ship-check-contract",
                "session-continuity-contract",
            },
            real_names,
        )
        self.assertNotIn("delete-comment", real_names)

        code = install.main(["--home", str(self.home), "--harness", "claude"])
        self.assertEqual(0, code)
        installed_claude = {path.name for path in (self.home / ".claude" / "skills").iterdir()}
        self.assertEqual(real_names, installed_claude)

        code_fx = install.main(["--home", str(self.home), "--harness", "fx"])
        self.assertEqual(0, code_fx)
        installed_fx = {path.name for path in (self.home / ".fx" / "skills").iterdir()}
        self.assertEqual(real_names, installed_fx)

    def test_an_empty_skill_set_is_refused_instead_of_installing_nothing(self) -> None:
        stderr = io.StringIO()
        with mock.patch.object(install, "SKILL_DIRS", ()):
            with contextlib.redirect_stderr(stderr):
                code = install.main(["--home", str(self.home), "--harness", "claude"])

        self.assertEqual(1, code)
        self.assertIn("no skill with a SKILL.md", stderr.getvalue())
        self.assertFalse((self.home / ".claude" / "skills").exists())

    def test_a_skill_directory_without_a_manifest_is_not_shipped(self) -> None:
        skills_dir = self.home / "repo-skills"
        contract_skill = skills_dir / "agents-contract"
        contract_skill.mkdir(parents=True)
        (contract_skill / "SKILL.md").write_text("---\nname: agents-contract\n---\n", encoding="utf-8")
        webby = skills_dir / "no-manifest-skill"
        webby.mkdir()

        with (
            mock.patch.object(install, "SKILLS_DIR", skills_dir),
            mock.patch.object(install, "SKILL_DIR", contract_skill),
        ):
            self.assertNotIn(webby, install._skill_dirs())

    def test_malformed_skill_manifests_are_refused(self) -> None:
        cases = {
            "no-open": ("bad-skill", "name: bad-skill\ndescription: Use when testing.\n---\n# Body\n"),
            "unclosed": ("bad-skill", "---\nname: bad-skill\ndescription: Use when testing.\n\n# Body\n"),
            "body-hr": ("bad-skill", "---\nname: bad-skill\ndescription: Use when testing.\n\n# Heading\n\n---\n"),
            "unquoted-colon": ("bad-skill", "---\nname: bad-skill\ndescription: Use when error: boom\n---\n# Body\n"),
            "no-name": ("bad-skill", "---\ndescription: Use when testing.\n---\n# Body\n"),
            "wrong-name": ("bad-skill", "---\nname: other-skill\ndescription: Use when testing.\n---\n# Body\n"),
            "no-desc": ("bad-skill", "---\nname: bad-skill\n---\n# Body\n"),
            "quoted-empty-desc": ("bad-skill", '---\nname: bad-skill\ndescription: ""\n---\n# Body\n'),
            "empty-block-desc": ("bad-skill", "---\nname: bad-skill\ndescription: >-\n---\n# Body\n"),
            "empty-block-before-key": ("bad-skill", "---\nname: bad-skill\ndescription: >-\nlicense: MIT\n---\n# Body\n"),
        }
        for label, (dirname, content) in cases.items():
            skill_dir = self.home / "bad-skills" / label / dirname
            skill_dir.mkdir(parents=True)
            manifest = skill_dir / "SKILL.md"
            manifest.write_text(content, encoding="utf-8")
            with self.subTest(case=label):
                with self.assertRaises(ValueError):
                    install.validate_skill(manifest)

        multiline_dir = self.home / "good-skills" / "multi-skill"
        multiline_dir.mkdir(parents=True)
        multiline_manifest = multiline_dir / "SKILL.md"
        multiline_manifest.write_text(
            '---\nname: "multi-skill"\ndescription: >-\n  Use when seeing error: name: other\n---\n# Body\n',
            encoding="utf-8",
        )
        install.validate_skill(multiline_manifest)

        broken_agents = self.home / "broken-agents"
        broken_agents.mkdir(parents=True)
        (broken_agents / "reviewer.md").write_text(
            "---\nname: reviewer\ndescription: Unclosed\n\n# Body\n---\n",
            encoding="utf-8",
        )
        agent_err = io.StringIO()
        with (
            mock.patch.object(install, "AGENTS_DIR", broken_agents),
            contextlib.redirect_stderr(agent_err),
        ):
            self.assertEqual(1, install.main(["--home", str(self.home), "--harness", "claude"]))
        self.assertIn("frontmatter", agent_err.getvalue())

        broken_dir = self.home / "repo-broken" / "agents-contract"
        broken_dir.mkdir(parents=True)
        (broken_dir / "SKILL.md").write_text(
            "---\nname: agents-contract\ndescription: MANDATORY broken\n\n# Missing closing fence\n",
            encoding="utf-8",
        )
        stderr = io.StringIO()
        with (
            mock.patch.object(install, "SKILL_DIRS", (broken_dir,)),
            contextlib.redirect_stderr(stderr),
        ):
            code = install.main(["--home", str(self.home), "--harness", "claude"])
        self.assertEqual(1, code)
        self.assertIn("frontmatter", stderr.getvalue())

    def test_nested_yaml_frontmatter_metadata_and_malformed_nested_blocks(self) -> None:
        valid_dir = self.home / "good-skills" / "nested-skill"
        valid_dir.mkdir(parents=True)
        valid_manifest = valid_dir / "SKILL.md"
        valid_manifest.write_text(
            '---\nname: nested-skill\ndescription: Use when validating nested metadata.\n'
            'license: MIT\nmetadata:\n  author: malikshi\n\n  version: "1.0.0"\n---\n# Body\n',
            encoding="utf-8",
        )
        install.validate_skill(valid_manifest)
        fields, _ = install._parse_frontmatter(valid_manifest)
        self.assertEqual("malikshi", fields.get("metadata.author"))
        self.assertEqual("1.0.0", fields.get("metadata.version"))

        base = "---\nname: bad-skill\ndescription: Use when testing.\n"
        malformed = {
            "non-key-prose": base + "metadata:\n  just indented prose\n---\n# Body\n",
            "inconsistent-indent": base + 'metadata:\n  author: malikshi\n    version: "1.0.0"\n---\n# Body\n',
            "unquoted-colon-nested": base + "metadata:\n  note: error: boom\n---\n# Body\n",
            "empty-nested-before-key": base + "metadata:\n\nlicense: MIT\n---\n# Body\n",
            "trailing-blank-before-key": base + "metadata:\n  author: malikshi\n\nlicense: MIT\n---\n# Body\n",
            "nested-description-before-key": "---\nname: bad-skill\ndescription:\n  sub: val\nlicense: MIT\n---\n# Body\n",
            "tab-indent": base + "metadata:\n\tauthor: malikshi\n---\n# Body\n",
            "mixed-tab-indent": base + 'metadata:\n  author: malikshi\n\tversion: "1.0.0"\n---\n# Body\n',
        }
        for label, content in malformed.items():
            bad_dir = self.home / "bad-nested" / label / "bad-skill"
            bad_dir.mkdir(parents=True)
            manifest = bad_dir / "SKILL.md"
            manifest.write_text(content, encoding="utf-8")
            with self.subTest(case=label):
                with self.assertRaises(ValueError):
                    install.validate_skill(manifest)

    def test_apply_creates_links_that_resolve_to_the_contract(self) -> None:
        plan = install.plan_harnesses(self.home)["claude"]

        install.apply_plan(plan, install.CONTRACT_DIR, dry_run=False)

        for target in plan.links:
            self.assertTrue(target.exists(), target)

    def test_second_run_reports_unchanged_instead_of_relinking(self) -> None:
        plan = install.plan_harnesses(self.home)["claude"]
        install.apply_plan(plan, install.CONTRACT_DIR, dry_run=False)

        actions = install.apply_plan(plan, install.CONTRACT_DIR, dry_run=False)

        self.assertTrue(all("unchanged" in action for action in actions), actions)

    def test_dry_run_reports_unchanged_and_writes_nothing(self) -> None:
        plan = install.plan_harnesses(self.home)["claude"]
        install.apply_plan(plan, install.CONTRACT_DIR, dry_run=False)

        actions = install.apply_plan(plan, install.CONTRACT_DIR, dry_run=True)

        self.assertTrue(all("unchanged" in action for action in actions), actions)


class GrokRulesTestCase(unittest.TestCase):
    def test_grok_gets_every_companion_as_a_standalone_rule(self) -> None:
        plan = install.plan_harnesses(Path("/tmp/any"))["grok"]

        self.assertIsNotNone(plan.rules_dir)
        rendered = install.render_grok_rules(install.CONTRACT_DIR)
        self.assertEqual(set(install.COMPANIONS), set(rendered))

    def test_rendered_rules_match_the_contract_files(self) -> None:
        rendered = install.render_grok_rules(install.CONTRACT_DIR)

        for name, text in rendered.items():
            self.assertEqual(
                (install.CONTRACT_DIR / name).read_text(encoding="utf-8"), text
            )


class MirrorTestCase(unittest.TestCase):
    _CONTRACT_MIRROR_PAIRS = (
        ("AGENTS.md", "contract.md"),
        ("codedna.md", "codedna.md"),
        ("RTK.md", "commands.md"),
        ("semble.md", "semble.md"),
        ("caveman.md", "caveman.md"),
        ("ponytail.md", "ponytail.md"),
        ("loop.md", "loop.md"),
        ("review.md", "review.md"),
    )

    def test_mirrors_generate_byte_identical_to_their_sources(self) -> None:
        skill = Path(tempfile.mkdtemp()) / "agents-contract"
        self.addCleanup(lambda: __import__("shutil").rmtree(skill.parent, ignore_errors=True))
        targets = install.sync_contract_mirror(install.CONTRACT_DIR, skill)

        self.assertEqual(
            [skill / "references" / dest for _, dest in self._CONTRACT_MIRROR_PAIRS],
            [path for path, _ in targets],
        )
        self.assertTrue(all(action == "wrote" for _, action in targets), targets)
        for (source, _), (target, _) in zip(self._CONTRACT_MIRROR_PAIRS, targets, strict=True):
            self.assertEqual((install.CONTRACT_DIR / source).read_bytes(), target.read_bytes())

    def test_checked_in_mirrors_match_their_sources(self) -> None:
        for source, mirror in self._CONTRACT_MIRROR_PAIRS:
            with self.subTest(mirror=mirror):
                self.assertEqual(
                    (install.CONTRACT_DIR / source).read_bytes(),
                    (install.SKILL_DIR / "references" / mirror).read_bytes(),
                    mirror,
                )

    def test_a_dry_run_writes_no_mirror_and_reports_the_action(self) -> None:
        skill = Path(tempfile.mkdtemp()) / "agents-contract"
        self.addCleanup(lambda: __import__("shutil").rmtree(skill.parent, ignore_errors=True))

        targets = install.sync_contract_mirror(install.CONTRACT_DIR, skill, dry_run=True)

        self.assertTrue(all(action == "wrote" for _, action in targets), targets)
        for path, _ in targets:
            self.assertFalse(path.exists(), path)

    def test_second_mirror_run_reports_unchanged(self) -> None:
        skill = Path(tempfile.mkdtemp()) / "agents-contract"
        self.addCleanup(lambda: __import__("shutil").rmtree(skill.parent, ignore_errors=True))
        install.sync_contract_mirror(install.CONTRACT_DIR, skill)

        targets = install.sync_contract_mirror(install.CONTRACT_DIR, skill)

        self.assertTrue(all(action == "unchanged" for _, action in targets), targets)

    def test_agent_references_mirror_every_canonical_agent_byte_identically(self) -> None:
        team_skill = Path(tempfile.mkdtemp()) / "agent-teams-contract"
        team_skill.mkdir(parents=True)
        self.addCleanup(lambda: __import__("shutil").rmtree(team_skill.parent, ignore_errors=True))

        written = install.sync_agent_references(install.AGENTS_DIR, team_skill)
        expected_names = sorted(p.name for p in install.AGENTS_DIR.glob("*.md"))
        self.assertEqual(expected_names, [path.name for path, _ in written])
        self.assertTrue(all(action == "wrote" for _, action in written), written)
        for path, _ in written:
            self.assertEqual((install.AGENTS_DIR / path.name).read_bytes(), path.read_bytes())

        rerun = install.sync_agent_references(install.AGENTS_DIR, team_skill)
        self.assertTrue(all(action == "unchanged" for _, action in rerun), rerun)

    def test_skill_companions_sync_all_sibling_references_byte_identically(self) -> None:
        skills_dir = Path(tempfile.mkdtemp()) / "skills"
        self.addCleanup(lambda: __import__("shutil").rmtree(skills_dir.parent, ignore_errors=True))
        expected = {
            skills_dir / "agent-teams-contract" / "references" / "loop.md": install.CONTRACT_DIR / "loop.md",
            skills_dir / "agent-teams-contract" / "references" / "review.md": install.CONTRACT_DIR / "review.md",
            skills_dir / "ship-check-contract" / "references" / "review.md": install.CONTRACT_DIR / "review.md",
            skills_dir / "session-continuity-contract" / "references" / "loop.md": install.CONTRACT_DIR / "loop.md",
            **{
                skills_dir / "ship-check-contract" / "references" / source.name: source
                for source in sorted(install.AGENTS_DIR.glob("*.md"))
            },
        }

        dry = install.sync_skill_companions(install.CONTRACT_DIR, install.AGENTS_DIR, skills_dir, dry_run=True)
        self.assertEqual(set(expected), {path for path, _ in dry})
        self.assertTrue(all(action == "wrote" for _, action in dry), dry)
        for path, _ in dry:
            self.assertFalse(path.exists(), path)

        written = install.sync_skill_companions(install.CONTRACT_DIR, install.AGENTS_DIR, skills_dir)
        self.assertEqual(set(expected), {path for path, _ in written})
        self.assertTrue(all(action == "wrote" for _, action in written), written)
        for target, source in expected.items():
            self.assertEqual(source.read_bytes(), target.read_bytes(), target)

        rerun = install.sync_skill_companions(install.CONTRACT_DIR, install.AGENTS_DIR, skills_dir)
        self.assertTrue(all(action == "unchanged" for _, action in rerun), rerun)

    def test_plugin_agents_sync_renders_claude_format_and_tracks_drift(self) -> None:
        plugin_agents = Path(tempfile.mkdtemp()) / "agents"
        self.addCleanup(lambda: __import__("shutil").rmtree(plugin_agents.parent, ignore_errors=True))
        sources = sorted(install.AGENTS_DIR.glob("*.md"))
        expected_names = [source.name for source in sources]

        dry = install.sync_plugin_agents(install.AGENTS_DIR, plugin_agents, dry_run=True)
        self.assertEqual(expected_names, [path.name for path, _ in dry])
        self.assertTrue(all(action == "wrote" for _, action in dry), dry)
        for path, _ in dry:
            self.assertFalse(path.exists(), path)

        written = install.sync_plugin_agents(install.AGENTS_DIR, plugin_agents)
        self.assertTrue(all(action == "wrote" for _, action in written), written)
        for source in sources:
            expected = install.render_agent(source, "claude").encode("utf-8")
            self.assertEqual(expected, (plugin_agents / source.name).read_bytes(), source.name)

        rerun = install.sync_plugin_agents(install.AGENTS_DIR, plugin_agents)
        self.assertTrue(all(action == "unchanged" for _, action in rerun), rerun)

        drifted = plugin_agents / "reviewer.md"
        drifted.write_text("DRIFTED\n", encoding="utf-8")
        dry_drift = dict(install.sync_plugin_agents(install.AGENTS_DIR, plugin_agents, dry_run=True))
        self.assertEqual("replaced", dry_drift[drifted])
        self.assertEqual("DRIFTED\n", drifted.read_text(encoding="utf-8"))

        fixed = dict(install.sync_plugin_agents(install.AGENTS_DIR, plugin_agents))
        self.assertEqual("replaced", fixed[drifted])
        self.assertEqual(
            install.render_agent(install.AGENTS_DIR / "reviewer.md", "claude").encode("utf-8"),
            drifted.read_bytes(),
        )
        self.assertEqual([], install.sync_plugin_agents(plugin_agents / "missing", plugin_agents))


class ProjectScopeTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(
            lambda: __import__("shutil").rmtree(self.root, ignore_errors=True)
        )

    def apply(self, dry_run: bool = False) -> list[str]:
        actions: list[str] = []
        emitted: set = set()
        for plan in install.plan_project(self.root).values():
            unique = install.HarnessPlan(
                plan.harness,
                {t: s for t, s in plan.links.items() if t not in emitted},
                plan.rules_dir,
                plan.copy,
                plan.dirs,
            )
            emitted.update(unique.links)
            emitted.update(unique.dirs)
            actions.extend(install.apply_plan(unique, install.CONTRACT_DIR, dry_run))
        return actions

    def test_project_install_writes_real_files_not_symlinks(self) -> None:
        self.apply()

        for name in ("AGENTS.md", "CLAUDE.md", *install.COMPANIONS):
            path = self.root / name
            self.assertTrue(path.is_file(), path)
            self.assertFalse(path.is_symlink(), path)

    def test_project_install_carries_no_absolute_path_to_the_source_checkout(self) -> None:
        self.apply()

        for path in self.root.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".json"}:
                text = path.read_text(encoding="utf-8", errors="ignore")
                self.assertNotIn(str(install.CONTRACT_DIR), text, path)

    def test_agy_project_install_does_not_duplicate_the_contract_bytes(self) -> None:
        install.main(["--scope", "project", "--root", str(self.root), "--harness", "agy"])

        self.assertTrue((self.root / "AGENTS.md").is_file())
        self.assertFalse(
            (self.root / "GEMINI.md").exists(),
            "agy loads AGENTS.md hierarchically and dedups by realpath, so a second "
            "identical GEMINI.md only spends its 24 KB per-file and 20,000-token budget twice",
        )

    def test_project_contract_names_every_companion_and_imports_none(self) -> None:
        self.apply()

        contract = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotRegex(contract, r"(?m)^@\S+$")
        for name in install.COMPANIONS:
            self.assertIn(name, contract)

    def test_project_aliases_cover_non_agents_harnesses(self) -> None:
        plans = install.plan_project(self.root)

        for harness, alias in (
            ("claude", "CLAUDE.md"),
            ("gemini", "GEMINI.md"),
            ("crush", "CRUSH.md"),
            ("aider", "CONVENTIONS.md"),
            ("qwen", "QWEN.md"),
        ):
            with self.subTest(harness=harness):
                self.assertEqual(
                    install.CONTRACT_DIR / "AGENTS.md",
                    plans[harness].links[self.root / alias],
                )

    def test_every_project_harness_ships_the_companions_it_names(self) -> None:
        for harness in install.HARNESSES:
            with self.subTest(harness=harness):
                root = Path(tempfile.mkdtemp())
                self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
                install.main(
                    [
                        "--scope",
                        "project",
                        "--root",
                        str(root),
                        "--harness",
                        harness,
                    ]
                )
                missing = [
                    name for name in install.COMPANIONS if not (root / name).is_file()
                ]
                self.assertEqual([], missing, harness)

    def test_check_reports_a_clean_project_install(self) -> None:
        self.apply()

        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = install.main(["--scope", "project", "--root", str(self.root), "--check"])

        self.assertEqual(0, code)
        self.assertIn("all selected paths match", stdout.getvalue())

    def test_check_reports_stale_state_without_rewriting(self) -> None:
        self.apply()
        agents = self.root / "AGENTS.md"
        agents.write_text("DRIFTED\n", encoding="utf-8")
        stderr = io.StringIO()

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            code = install.main(["--scope", "project", "--root", str(self.root), "--check"])

        self.assertEqual(1, code)
        self.assertIn("stale", stderr.getvalue())
        self.assertEqual("DRIFTED\n", agents.read_text(encoding="utf-8"))

    def test_check_detects_a_missing_target_in_a_path_containing_unchanged(self) -> None:
        root = Path(tempfile.mkdtemp(prefix="unchanged-project-"))
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        install.main(["--scope", "project", "--root", str(root), "--harness", "claude"])
        (root / "RTK.md").unlink()
        stderr = io.StringIO()

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            code = install.main(["--scope", "project", "--root", str(root), "--check"])

        self.assertEqual(1, code)
        self.assertIn("stale", stderr.getvalue())

    def test_second_project_run_reports_unchanged(self) -> None:
        self.apply()

        actions = self.apply()

        self.assertTrue(all("unchanged" in action for action in actions), actions)


class DryRunTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.home, ignore_errors=True))

    def test_dry_run_writes_no_harness_settings(self) -> None:
        install.main(
            ["--home", str(self.home), "--harness", "commandcode", "--dry-run"]
        )

        self.assertEqual([], list(self.home.rglob("*")))


class ConflictGuardTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(
            lambda: __import__("shutil").rmtree(self.root, ignore_errors=True)
        )
        self.plans = install.plan_project(self.root)
        self.chosen = install.HARNESSES

    def test_foreign_agents_md_is_reported_once_as_a_conflict(self) -> None:
        (self.root / "AGENTS.md").write_text("MY OWN RULES\n", encoding="utf-8")

        conflicts = install.find_conflicts(self.plans, self.chosen, install.CONTRACT_DIR)

        self.assertEqual([self.root / "AGENTS.md"], conflicts)

    def test_install_refuses_a_foreign_agents_md_and_leaves_it_intact(self) -> None:
        agents = self.root / "AGENTS.md"
        agents.write_text("MY OWN RULES\n", encoding="utf-8")

        code = install.main(["--scope", "project", "--root", str(self.root)])

        self.assertEqual(1, code)
        self.assertEqual("MY OWN RULES\n", agents.read_text(encoding="utf-8"))

    def test_force_replaces_a_foreign_agents_md_without_a_backup(self) -> None:
        agents = self.root / "AGENTS.md"
        agents.write_text("MY OWN RULES\n", encoding="utf-8")

        code = install.main(
            ["--scope", "project", "--root", str(self.root), "--force"]
        )

        self.assertEqual(0, code)
        self.assertNotEqual("MY OWN RULES\n", agents.read_text(encoding="utf-8"))
        self.assertFalse((self.root / "AGENTS.md.bak").exists())

    def test_a_matching_file_is_not_a_conflict_so_re_runs_stay_quiet(self) -> None:
        self.apply()

        self.assertEqual(
            [], install.find_conflicts(self.plans, self.chosen, install.CONTRACT_DIR)
        )

    def test_a_symlink_the_installer_would_create_is_never_a_conflict(self) -> None:
        home = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(home, ignore_errors=True))
        agents = home / ".claude" / "AGENTS.md"
        agents.parent.mkdir(parents=True)
        agents.symlink_to(install.CONTRACT_DIR / "RTK.md")

        self.assertEqual(
            [],
            install.find_conflicts(
                install.plan_harnesses(home), ("claude",), install.CONTRACT_DIR
            ),
        )

    def test_a_symlink_at_a_project_target_is_a_conflict_because_project_scope_copies(
        self,
    ) -> None:
        agents = self.root / "AGENTS.md"
        agents.symlink_to(install.CONTRACT_DIR / "RTK.md")

        self.assertEqual(
            [agents], install.find_conflicts(self.plans, self.chosen, install.CONTRACT_DIR)
        )

    def test_a_foreign_grok_rules_file_is_a_conflict(self) -> None:
        rules = self.root / ".grok" / "rules"
        rules.mkdir(parents=True)
        (rules / "RTK.md").write_text("MY OWN\n", encoding="utf-8")

        conflicts = install.find_conflicts(self.plans, self.chosen, install.CONTRACT_DIR)

        self.assertEqual([rules / "RTK.md"], conflicts)

    def test_install_refuses_a_foreign_grok_rules_file(self) -> None:
        rules = self.root / ".grok" / "rules"
        rules.mkdir(parents=True)
        own = rules / "RTK.md"
        own.write_text("MY OWN\n", encoding="utf-8")

        code = install.main(["--scope", "project", "--root", str(self.root)])

        self.assertEqual(1, code)
        self.assertEqual("MY OWN\n", own.read_text(encoding="utf-8"))

    def test_project_scope_refuses_the_source_checkout_itself(self) -> None:
        before = sorted(p.name for p in install._HERE.iterdir())

        code = install.main(["--scope", "project", "--root", str(install._HERE)])

        self.assertEqual(1, code)
        self.assertEqual(before, sorted(p.name for p in install._HERE.iterdir()))

    def test_project_scope_refuses_a_nested_source_checkout_root(self) -> None:
        contract = install._HERE / "contract"
        before = (contract / "AGENTS.md").read_bytes()

        code = install.main(["--scope", "project", "--root", str(contract)])

        self.assertEqual(1, code)
        self.assertEqual(before, (contract / "AGENTS.md").read_bytes())

    def test_project_scope_refuses_a_parent_of_the_checkout(self) -> None:
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            code = install.main(["--scope", "project", "--root", str(install._HERE.parent)])

        self.assertEqual(1, code)
        self.assertIn("overlaps the lowheat source checkout", stderr.getvalue())

    def test_project_scope_refuses_a_file_root_cleanly(self) -> None:
        root = Path(tempfile.mkdtemp()) / "not-a-root"
        root.write_text("x\n", encoding="utf-8")
        self.addCleanup(lambda: __import__("shutil").rmtree(root.parent, ignore_errors=True))
        stderr = io.StringIO()

        with contextlib.redirect_stderr(stderr):
            code = install.main(["--scope", "project", "--root", str(root)])

        self.assertEqual(1, code)
        self.assertIn("is not a directory", stderr.getvalue())

    def test_project_scope_refuses_staged_and_parent_symlinks_without_clobbering_outside_files(self) -> None:
        outside_file = Path(tempfile.mkdtemp()) / "victim.txt"
        self.addCleanup(lambda: __import__("shutil").rmtree(outside_file.parent, ignore_errors=True))
        outside_file.write_text("KEEP ME SAFE\n", encoding="utf-8")

        repo = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(repo, ignore_errors=True))
        (repo / "AGENTS.md.staged").symlink_to(outside_file)

        with contextlib.redirect_stdout(io.StringIO()):
            code = install.main(["--scope", "project", "--root", str(repo), "--harness", "codex"])

        self.assertEqual(0, code)
        self.assertEqual("KEEP ME SAFE\n", outside_file.read_text(encoding="utf-8"))
        self.assertTrue((repo / "AGENTS.md").is_file())
        self.assertFalse((repo / "AGENTS.md").is_symlink())

        outside_dir = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(outside_dir, ignore_errors=True))
        evil_repo = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(evil_repo, ignore_errors=True))
        (evil_repo / ".grok").symlink_to(outside_dir)

        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            code_no_force = install.main(["--scope", "project", "--root", str(evil_repo), "--harness", "grok"])
        self.assertEqual(1, code_no_force)
        self.assertEqual([], list(outside_dir.iterdir()))

        stderr_force = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr_force):
            code_force = install.main(["--scope", "project", "--root", str(evil_repo), "--harness", "grok", "--force"])
        self.assertEqual(1, code_force)
        self.assertIn("symlinked directory", stderr_force.getvalue())
        self.assertEqual([], list(outside_dir.iterdir()))

    def test_non_utf8_agent_and_rules_targets_refuse_conflict_and_replace_with_force(self) -> None:
        home = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(home, ignore_errors=True))
        agent = home / ".claude" / "agents" / "reviewer.md"
        agent.parent.mkdir(parents=True)
        agent.write_bytes(b"\xff\xfe\x00binary")

        stderr = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            self.assertEqual(1, install.main(["--home", str(home), "--harness", "claude"]))
            self.assertEqual(1, install.main(["--home", str(home), "--harness", "claude", "--check"]))
        self.assertIn("refusing to overwrite", stderr.getvalue())
        self.assertEqual(b"\xff\xfe\x00binary", agent.read_bytes())

        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, install.main(["--home", str(home), "--harness", "claude", "--force", "--dry-run"]))
            self.assertEqual(0, install.main(["--home", str(home), "--harness", "claude", "--force"]))
        self.assertIn("independent code reviewer", agent.read_text(encoding="utf-8"))

        grok_rule = self.root / ".grok" / "rules" / "RTK.md"
        grok_rule.parent.mkdir(parents=True)
        grok_rule.write_bytes(b"\xff\xfe\x00rule")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(1, install.main(["--scope", "project", "--root", str(self.root), "--harness", "grok"]))
            self.assertEqual(0, install.main(["--scope", "project", "--root", str(self.root), "--harness", "grok", "--force", "--dry-run"]))
            self.assertEqual(0, install.main(["--scope", "project", "--root", str(self.root), "--harness", "grok", "--force"]))
        self.assertIn("Rust Token Killer", grok_rule.read_text(encoding="utf-8"))

    def apply(self) -> None:
        install.main(["--scope", "project", "--root", str(self.root)])


class UninstallTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.home = Path(tempfile.mkdtemp())
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.home, ignore_errors=True))
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, ignore_errors=True))

    def run_main(self, *args: str) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = install.main(list(args))
        return code, stdout.getvalue(), stderr.getvalue()

    def test_user_uninstall_removes_links_skills_and_rendered_agents(self) -> None:
        self.assertEqual(0, self.run_main("--home", str(self.home), "--harness", "claude")[0])

        code, output, _ = self.run_main(
            "--home", str(self.home), "--harness", "claude", "--uninstall"
        )

        self.assertEqual(0, code)
        self.assertIn("removed", output)
        base = self.home / ".claude"
        for name in ("AGENTS.md", "CLAUDE.md", *install.COMPANIONS):
            target = base / name
            self.assertFalse(target.exists() or target.is_symlink(), target)
        self.assertFalse((base / "skills" / "agents-contract").exists())
        self.assertFalse((base / "agents" / "reviewer.md").exists())
        self.assertEqual([], [p for p in base.rglob("*") if p.is_file() or p.is_symlink()])

    def test_user_uninstall_keeps_edited_agents_and_foreign_links(self) -> None:
        self.run_main("--home", str(self.home), "--harness", "claude")
        agent = self.home / ".claude" / "agents" / "reviewer.md"
        agent.write_text("MY OWN AGENT\n", encoding="utf-8")
        foreign = self.home / ".claude" / "RTK.md"
        foreign.unlink()
        foreign.symlink_to(self.home / "elsewhere.md")

        code, output, _ = self.run_main(
            "--home", str(self.home), "--harness", "claude", "--uninstall"
        )

        self.assertEqual(0, code)
        self.assertIn(f"kept {agent} (not owned)", output)
        self.assertIn(f"kept {foreign} (not owned)", output)
        self.assertEqual("MY OWN AGENT\n", agent.read_text(encoding="utf-8"))
        self.assertTrue(foreign.is_symlink())
        self.assertFalse((self.home / ".claude" / "AGENTS.md").exists())

    def test_user_uninstall_removes_a_copied_skill_tree_only_when_identical(self) -> None:
        self.run_main("--home", str(self.home), "--harness", "fx")
        tree = self.home / ".fx" / "skills" / "agents-contract"
        self.assertTrue(tree.is_dir())

        code, output, _ = self.run_main(
            "--home", str(self.home), "--harness", "fx", "--uninstall"
        )

        self.assertEqual(0, code)
        self.assertIn(f"removed {tree}", output)
        self.assertFalse(tree.exists())

        self.run_main("--home", str(self.home), "--harness", "fx")
        (tree / "SKILL.md").write_text("USER EDIT\n", encoding="utf-8")
        code, output, _ = self.run_main(
            "--home", str(self.home), "--harness", "fx", "--uninstall"
        )
        self.assertEqual(0, code)
        self.assertIn(f"kept {tree} (not owned)", output)
        self.assertTrue(tree.is_dir())

    def test_user_uninstall_resolves_legacy_skill_chains_before_removing_them(self) -> None:
        central = self.home / ".agents" / "skills" / "agents-contract"
        central.parent.mkdir(parents=True)
        central.symlink_to(install.SKILL_DIR)
        chained = [
            self.home / ".factory" / "skills" / "agents-contract",
            self.home / ".pi" / "agent" / "skills" / "agents-contract",
            self.home / ".jcode" / "skills" / "agents-contract",
        ]
        for target in chained:
            target.parent.mkdir(parents=True)
            target.symlink_to(central)

        code, _, _ = self.run_main("--home", str(self.home), "--harness", "all", "--uninstall")

        self.assertEqual(0, code)
        self.assertFalse(central.is_symlink(), central)
        for target in chained:
            self.assertFalse(target.is_symlink(), target)

    def test_grok_uninstall_removes_rules_and_prior_agent_renders(self) -> None:
        self.run_main("--home", str(self.home), "--harness", "grok")
        current = install.render_agent(install.AGENTS_DIR / "reviewer.md", "grok")
        body = current.split("---", 2)[2]
        stale_header = (
            "---\n"
            "name: reviewer\n"
            "description: Independent ship-gate review of a finished change.\n"
            "readonly: true\n"
            "tools: shell_command, read_file, grep, glob\n"
            "---"
        )
        agent = self.home / ".grok" / "agents" / "reviewer.md"
        agent.write_text(stale_header + body, encoding="utf-8")

        code, output, _ = self.run_main(
            "--home", str(self.home), "--harness", "grok", "--uninstall"
        )

        self.assertEqual(0, code)
        self.assertIn(f"removed {agent}", output)
        for name in install.COMPANIONS:
            rule = self.home / ".grok" / "rules" / name
            self.assertFalse(rule.exists() or rule.is_symlink(), rule)

    def test_project_uninstall_keeps_a_modified_file_and_removes_the_rest(self) -> None:
        self.run_main("--scope", "project", "--root", str(self.root), "--harness", "claude")
        agents = self.root / "AGENTS.md"
        agents.write_text("PROJECT OWN\n", encoding="utf-8")

        code, output, _ = self.run_main(
            "--scope", "project", "--root", str(self.root), "--harness", "claude", "--uninstall"
        )

        self.assertEqual(0, code)
        self.assertIn(f"kept {agents} (not owned)", output)
        self.assertEqual("PROJECT OWN\n", agents.read_text(encoding="utf-8"))
        for name in ("CLAUDE.md", *install.COMPANIONS):
            target = self.root / name
            self.assertFalse(target.exists() or target.is_symlink(), target)

    def test_uninstall_dry_run_reports_without_removing(self) -> None:
        self.run_main("--home", str(self.home), "--harness", "claude")

        code, output, _ = self.run_main(
            "--home", str(self.home), "--harness", "claude", "--uninstall", "--dry-run"
        )

        self.assertEqual(0, code)
        self.assertIn("remove", output)
        self.assertIn("(dry run)", output)
        self.assertTrue((self.home / ".claude" / "AGENTS.md").is_symlink())

    def test_uninstall_never_syncs_the_checkout_mirrors(self) -> None:
        self.run_main("--home", str(self.home), "--harness", "claude")

        with mock.patch.object(install, "_sync_mirrors") as sync:
            code, _, _ = self.run_main(
                "--home", str(self.home), "--harness", "claude", "--uninstall"
            )

        self.assertEqual(0, code)
        sync.assert_not_called()

    def test_second_uninstall_reports_missing_and_exits_zero(self) -> None:
        self.run_main("--home", str(self.home), "--harness", "claude")
        self.run_main("--home", str(self.home), "--harness", "claude", "--uninstall")

        code, output, _ = self.run_main(
            "--home", str(self.home), "--harness", "claude", "--uninstall"
        )

        self.assertEqual(0, code)
        self.assertIn("missing", output)

    def test_check_and_uninstall_cannot_be_combined(self) -> None:
        code, _, stderr = self.run_main(
            "--home", str(self.home), "--harness", "claude", "--uninstall", "--check"
        )

        self.assertEqual(1, code)
        self.assertIn("cannot be combined", stderr)

    def test_project_uninstall_refuses_a_symlinked_parent_inside_root(self) -> None:
        outside = Path(tempfile.mkdtemp())
        evil = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(outside, ignore_errors=True))
        self.addCleanup(lambda: __import__("shutil").rmtree(evil, ignore_errors=True))
        (outside / "rules").mkdir()
        rule = outside / "rules" / "AGENTS.md"
        rule.write_text("OUTSIDE\n", encoding="utf-8")
        (evil / ".grok").symlink_to(outside)
        agents = evil / "AGENTS.md"
        agents.write_bytes((install.CONTRACT_DIR / "AGENTS.md").read_bytes())

        code, _, stderr = self.run_main(
            "--scope", "project", "--root", str(evil), "--harness", "grok", "--uninstall"
        )

        self.assertEqual(1, code)
        self.assertIn("symlinked directory", stderr)
        self.assertEqual("OUTSIDE\n", rule.read_text(encoding="utf-8"))
        self.assertTrue(agents.is_file(), "no target may be removed before the preflight passes")


if __name__ == "__main__":
    unittest.main()
