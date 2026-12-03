"""test_docs.py — Guardrails for the thin contract and skill mirrors.

exports: class DocsTestCase
used_by: none
rules:   Assert structure and source-to-mirror equality without writing files. The contract must stay thin and under the 24,000-byte per-file rule cap, reference companions by name rather than importing them; every reference path each skill names must exist inside that skill's own directory, all 20 skill reference mirrors and Claude plugin agents must match their contract sources, the skill and contract must agree on precedence, gates, trailers, companion alignment, and the compliance record, the README companion prose must name every registered companion, plugin manifests and skill metadata must keep version parity with pyproject.toml, the caveman and ponytail companions must stay text-only without upstream skill, plugin, binary, layer, or slash-command references, the semble companion must track verified 0.8.0 MCP and subagent usage without bare clear commands, the RTK companion must track verified 1.3.0 infra/git/recall/gain surfaces, the CodeDNA companion must match codedna_check.py's docstring, flag, exit-code, and suffix contracts, the loop companion must align with builder's 9-field unit return, review.md's ship gate, and session-continuity-contract's resume/retro/handover contracts, and the review companion must pin the upstream taxonomy, reviewer-fallback gates, un-nested subsection hierarchy, canonical report/subject/loop-cap alignment with AGENTS.md, and catalog-printed model-panel naming without hardcoded personal aliases.
agent:   gemini-4-neon | google | 2026-12-03 | bcc23aea-cf9e-4fae-9fa3-93db28d164e6 | covered engineering+general contract, 20 standalone skill mirrors, skill metadata parity, and Claude/Codex plugin manifests
agent:   gemini-4-neon | google | 2026-12-03 | e07d18d7-58fe-4186-873e-72e887bf7cb8 | pinned caveman/ponytail cores, semble 0.8.0, RTK 1.3.0, and codedna.md checker parity
agent:   gemini-4-neon | google | 2026-12-03 | e07d18d7-58fe-4186-873e-72e887bf7cb8 | pinned review.md hierarchy, report/severity/loop-cap alignment, and normalized wrap-sensitive marker checks
agent:   gemini-4-neon | google | 2026-12-03 | e07d18d7-58fe-4186-873e-72e887bf7cb8 | pinned loop.md builder-return, TDD/CodeDNA, review-gate, and continuity-handover alignment
agent:   gemini-4-neon | google | 2026-12-04 | e07d18d7-58fe-4186-873e-72e887bf7cb8 | pinned AGENTS.md and agents-contract SKILL.md cross-companion parity
message: Kept above the 800-line soft ceiling as one cohesive contract/packaging guardrail suite until suite reorganization.
"""

from __future__ import annotations

import importlib
import json
import re
import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

install = importlib.import_module("install")
AGENTS = install.CONTRACT_DIR / "AGENTS.md"
SKILL = install.SKILL_DIR / "SKILL.md"
MAX_CONTRACT_WORDS = 5400
MAX_RULE_BYTES = 24_000


class DocsTestCase(unittest.TestCase):
    def test_contract_is_thin(self) -> None:
        text = AGENTS.read_text(encoding="utf-8")

        self.assertLess(len(text.split()), MAX_CONTRACT_WORDS)
        self.assertNotRegex(text, r"(?m)^@\S+$")

    def test_contract_and_companions_fit_24kb_rule_cap(self) -> None:
        paths = (
            AGENTS,
            *(install.CONTRACT_DIR / name for name in install.COMPANIONS),
            install.CONTRACT_DIR / "continue.md",
            *sorted(install.AGENTS_DIR.glob("*.md")),
            *(skill / "SKILL.md" for skill in install.SKILL_DIRS),
        )
        for path in paths:
            with self.subTest(path=path.name):
                self.assertLessEqual(len(path.read_bytes()), MAX_RULE_BYTES)

    def test_contract_has_a_version_line(self) -> None:
        first_page = AGENTS.read_text(encoding="utf-8").split("\n\n", 2)[1]

        self.assertRegex(first_page, r"^Contract-Version: \d{4}-\d{2}-\d{2}\.\d+$")

    def test_every_companion_exists_and_is_named(self) -> None:
        text = AGENTS.read_text(encoding="utf-8")

        for name in install.COMPANIONS:
            self.assertTrue((install.CONTRACT_DIR / name).is_file(), name)
            self.assertIn(name, text)

    def test_skill_mirrors_match_their_sources(self) -> None:
        agent_names = ("auditor.md", "builder.md", "review-finder.md", "reviewer.md")
        pairs = (
            (AGENTS, install.SKILL_DIR / "references" / "contract.md"),
            (install.CONTRACT_DIR / "codedna.md", install.SKILL_DIR / "references" / "codedna.md"),
            (install.CONTRACT_DIR / "RTK.md", install.SKILL_DIR / "references" / "commands.md"),
            (install.CONTRACT_DIR / "semble.md", install.SKILL_DIR / "references" / "semble.md"),
            (install.CONTRACT_DIR / "caveman.md", install.SKILL_DIR / "references" / "caveman.md"),
            (install.CONTRACT_DIR / "ponytail.md", install.SKILL_DIR / "references" / "ponytail.md"),
            (install.CONTRACT_DIR / "loop.md", install.SKILL_DIR / "references" / "loop.md"),
            (install.CONTRACT_DIR / "review.md", install.SKILL_DIR / "references" / "review.md"),
            *(
                (install.AGENTS_DIR / name, install.SKILLS_DIR / "agent-teams-contract" / "references" / name)
                for name in agent_names
            ),
            (install.CONTRACT_DIR / "loop.md", install.SKILLS_DIR / "agent-teams-contract" / "references" / "loop.md"),
            (install.CONTRACT_DIR / "review.md", install.SKILLS_DIR / "agent-teams-contract" / "references" / "review.md"),
            *(
                (install.AGENTS_DIR / name, install.SKILLS_DIR / "ship-check-contract" / "references" / name)
                for name in agent_names
            ),
            (install.CONTRACT_DIR / "review.md", install.SKILLS_DIR / "ship-check-contract" / "references" / "review.md"),
            (
                install.CONTRACT_DIR / "loop.md",
                install.SKILLS_DIR / "session-continuity-contract" / "references" / "loop.md",
            ),
        )

        self.assertEqual(20, len(pairs))
        self.assertEqual(
            {mirror for _, mirror in pairs},
            set(install.SKILLS_DIR.glob("*/references/*.md")),
        )
        for source, mirror in pairs:
            with self.subTest(mirror=str(mirror.relative_to(install.SKILLS_DIR))):
                self.assertEqual(source.read_bytes(), mirror.read_bytes(), mirror)

    def test_loop_companion_pins_the_unit_gates(self) -> None:
        loop = " ".join((install.CONTRACT_DIR / "loop.md").read_text(encoding="utf-8").split())

        for marker in (
            "Step 0",
            "Work Loop 1",
            "Work Loop 2–3",
            "CodeDNA headers",
            "Three attempts maximum",
            "pre-unit state",
            "fresh three-attempt budget",
            "5 Merge, then review",
            "UNIT:",
            "BLOCKED",
            "cost to undo",
            "project-owned `RULES.md`",
            "rulebook, not",
            "contract and companions are read-only",
        ):
            self.assertIn(marker, loop)
        self.assertNotIn("drops the gist's `RULES.md`", loop)
        self.assertNotIn("5 Self-review", loop)

    def test_loop_companion_aligns_builder_review_and_continuity_contracts(self) -> None:
        loop = " ".join((install.CONTRACT_DIR / "loop.md").read_text(encoding="utf-8").split())
        contract = " ".join(AGENTS.read_text(encoding="utf-8").split())
        builder = (install.AGENTS_DIR / "builder.md").read_text(encoding="utf-8")

        for field in ("UNIT", "VERDICT", "REASON", "CHANGED", "CHECKED", "REJECTED", "EVIDENCE", "SCOPE", "NEXT"):
            with self.subTest(return_field=field):
                self.assertIn(f"{field}:", loop)
                self.assertIn(f"{field}:", builder)
                self.assertIn(f"`{field}`", contract)
        for marker in (
            "if `UNIT`, `CHECK`, or `WRITES` is missing",
            "Follow TDD (`RED → GREEN → IMPROVE`)",
            "`codedna_check.py`",
            "revert the failed attempt",
            "non-git workspaces",
            "separate `git worktree` (never a bare branch switch",
            "git rev-parse -q --verify HEAD || echo unborn",
            "git symbolic-ref -q HEAD || echo detached",
            "git diff --binary",
            "git diff --cached --binary",
            "pre-existing untracked git files, or non-git files",
            "clean at `HEAD` (otherwise sequence in the primary workspace)",
            "each `VERDICT: PASS` unit's `WRITES:` delta",
            "outside `PASS` units' `WRITES:`",
            "stop `BLOCKED` immediately without clobbering user work",
            "before final independent review and `ship-check-contract`",
            "`ship-check-contract` Stage E (`release-gate` / `Ship Packet` refresh)",
            "inline five-element review completed",
            "budget cap, or `>80%` context pressure",
            "Shared branches, merges, releases, and STOP triggers",
            "coordinator confirms read-only reviewers left the worktree unchanged",
            "`INTRODUCED MEDIUM`",
            '"Keep" here means keep in the working tree',
            "skip `RULES.md` if no durable cross-file invariant",
            "`DONE_WITH_CONCERNS`",
            "`Handover Status:`",
            "resume intake",
        ):
            with self.subTest(loop_marker=marker):
                self.assertIn(marker, loop)
        for retired in ('"Ship" here means', "Karpathy-style loop gist", "At minimum, a `FAIL` or `BLOCKED` return", "git diff HEAD --name-only"):
            with self.subTest(retired=retired):
                self.assertNotIn(retired, loop)

    def test_teams_continuity_and_builder_align_with_loop_boundaries(self) -> None:
        contract = " ".join(AGENTS.read_text(encoding="utf-8").split())
        teams = " ".join((install.SKILLS_DIR / "agent-teams-contract" / "SKILL.md").read_text(encoding="utf-8").split())
        continuity = " ".join(
            (install.SKILLS_DIR / "session-continuity-contract" / "SKILL.md").read_text(encoding="utf-8").split()
        )
        builder = " ".join((install.AGENTS_DIR / "builder.md").read_text(encoding="utf-8").split())

        for marker in (
            "Separate `git worktree`",
            "git rev-parse -q --verify HEAD || echo unborn",
            "git diff --cached --binary",
            "clean at `HEAD` (otherwise sequence in the primary workspace)",
            "each `VERDICT: PASS` unit's `WRITES:` delta",
            "outside `PASS` units' `WRITES:`",
            "without `git commit`",
            "stop `BLOCKED` immediately without clobbering user work",
        ):
            with self.subTest(teams_marker=marker):
                self.assertIn(marker, teams)
        self.assertNotIn("git diff HEAD --name-only", teams)
        for marker in (
            "before final independent review and `ship-check-contract`",
            "`ship-check-contract` Stage E (`release-gate` / `Ship Packet` refresh)",
            "budget cap, or **>80% context usage**",
        ):
            with self.subTest(continuity_marker=marker):
                self.assertIn(marker, continuity)
        self.assertIn("before final review and `ship-check-contract`", contract)
        self.assertIn("when applicable, a fresh review round and Stage E `release-gate` afterward", contract)
        self.assertIn("snapshot or diff its pre-unit state", builder)
        self.assertIn("pre-existing untracked git files, or non-git files", builder)

    def test_contract_core_and_bootstrap_skill_align_with_companions(self) -> None:
        contract = " ".join(AGENTS.read_text(encoding="utf-8").split())
        skill = " ".join(SKILL.read_text(encoding="utf-8").split())

        for marker in (
            "where `RTK.md` is `commands.md`",
            "sibling workflow skills load on demand",
            "project `RULES.md` when present",
            "`UNIT`, `INPUT`, `OUTPUT`, `CHECK`, `FAILURE`, `WRITES`",
            "Verify `HEAD`/ref, `WRITES:` boundaries",
            "3-remediation cap, two rounds without new evidence, >80% context, or budget cap",
            "Idiomatic language naming",
            "commented source files only (never `.md`, `.json`, or plain text)",
            "single-line `/++`",
            "C/C++/F# `///`",
            "CRITICAL/HIGH (any age) and INTRODUCED MEDIUM block commit",
            "default `rtk read` copies verbatim",
            "inline five-element + STOP-trigger audit",
            "report `Read-only controls:`, and coordinator confirms unchanged worktree",
            "exact artifact/spec paths outside git",
            "2 consecutive rounds faulting one mechanism",
            "only if it removes machinery",
            "`semble` *(optional)*",
            "`superpowers` *(optional)*",
        ):
            with self.subTest(contract_marker=marker):
                self.assertIn(marker, contract)
        for retired in ("`camelCase` vars/fns", "CRITICAL or HIGH blocks commit", "`rtk read` equals `cat`"):
            with self.subTest(retired=retired):
                self.assertNotIn(retired, contract)
        for marker in (
            "3-remediation cap, 2 rounds without new evidence, >80% context, or budget cap",
            "CRITICAL/HIGH any age and INTRODUCED MEDIUM block commit",
            "inline five-element + STOP-trigger audit",
            "report `Read-only controls:` and have the coordinator confirm an unchanged worktree",
        ):
            with self.subTest(skill_marker=marker):
                self.assertIn(marker, skill)

    def test_project_rulebook_is_documented_but_not_installed(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        codedna = (install.CONTRACT_DIR / "codedna.md").read_text(encoding="utf-8")
        readme = (install.CONTRACT_DIR.parent / "README.md").read_text(encoding="utf-8")

        for marker in (
            "project-owned `RULES.md`",
            "installed contract copy",
            "The project's `RULES.md`, when present",
        ):
            self.assertIn(marker, contract)
        self.assertIn("rulebook, not a session ledger", codedna)
        self.assertIn("never installed by lowheat", readme)
        self.assertNotIn("RULES.md", install.COMPANIONS)

    def test_skill_and_contract_agree_on_precedence(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")

        self.assertIn("The project's `RULES.md`, when present", contract)
        self.assertIn("then the project's `RULES.md`", skill)
        self.assertIn("never relaxes the approval gates", skill)
        self.assertIn("It narrows this file; it never", contract)
        self.assertIn("relaxes the gates below", contract)

    def test_rulebook_gates_and_version_policy_are_pinned(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        readme = (install.CONTRACT_DIR.parent / "README.md").read_text(encoding="utf-8")

        self.assertIn("These gates hold whatever a project `RULES.md` says", contract)
        self.assertIn("approval before a commit or push", contract)
        self.assertIn("bump `N` for every change to any installed surface", contract)
        self.assertIn("never relaxes the approval", readme)

    def test_rejected_attempts_have_a_trailer(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")
        loop = (install.CONTRACT_DIR / "loop.md").read_text(encoding="utf-8")

        for text in (contract, skill):
            self.assertIn("AI-Rejected:", text)
        self.assertIn("`AI-Rejected:`", loop)

    def test_compliance_record_covers_local_reviews(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")

        for text in (contract, skill):
            self.assertIn("not required (small or local, no STOP trigger)", text)

    def test_direct_download_loops_match_installer_companions(self) -> None:
        readme = (install.CONTRACT_DIR.parent / "README.md").read_text(encoding="utf-8")
        loops = re.findall(r"^for f in ([^;]+); do$", readme, re.MULTILINE)

        self.assertEqual(2, len(loops))
        first, second = loops
        self.assertEqual(("AGENTS.md",) + install.COMPANIONS, tuple(first.split()))
        self.assertEqual(install.COMPANIONS, tuple(second.split()))
        self.assertNotIn("six companions", readme)

    def test_companion_prose_names_every_companion(self) -> None:
        readme = (install.CONTRACT_DIR.parent / "README.md").read_text(encoding="utf-8")
        prose = re.search(
            r"^The companions hold the detail.*?(?=\n\n)", readme, re.MULTILINE | re.DOTALL
        )

        self.assertIsNotNone(prose)
        for name in install.COMPANIONS:
            with self.subTest(name=name):
                self.assertIn(f"`{name}`", prose.group())

    def test_review_companion_pins_upstream_taxonomy_and_reviewer_fallback(self) -> None:
        review = " ".join((install.CONTRACT_DIR / "review.md").read_text(encoding="utf-8").split())
        contract = AGENTS.read_text(encoding="utf-8")

        for marker in (
            "Authority reconciliation",
            "Identity and correlation",
            "Representation and information loss",
            "nullish",
            "field-set drift",
            "Unresolved values stored as resolved",
            "Verification and observability",
            "Deduplicate by violated agreement and root cause",
            "subagent of the harness you are",
            "installed `reviewer`",
            "must not inherit the builder's beliefs",
            "fresh session of the builder's",
            "cannot rule out a review",
            "Name the actual reviewer",
            "recorded fallback",
            "usage model",
            "literal triggering sequence",
            "Question zero",
            "costs this product",
            "fix that did not need to happen is itself",
            "Before the first release",
            "Split by contiguous commits or by complete",
            "complete area or surface covering every changed file",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, review)
        self.assertIn("Never skip", contract)

    def test_review_companion_aligns_report_gates_and_hierarchy(self) -> None:
        raw = (install.CONTRACT_DIR / "review.md").read_text(encoding="utf-8")
        review = " ".join(raw.split())
        contract = " ".join(AGENTS.read_text(encoding="utf-8").split())

        headings = (
            "### Selection and isolation",
            "### When, subject, and brief",
            "### Model panel",
            "### Triage — mandatory before acting",
            "### Stopping rule and recording",
        )
        positions = [raw.index(f"\n{heading}\n") for heading in headings]
        self.assertEqual(sorted(positions), positions)
        for marker in (
            "Never review your own family's work",
            "Read-only controls:",
            "[Severity] [Dimension] [INTRODUCED|PRE-EXISTING]",
            "Examined (with/without findings):",
            "Not applicable (reason):",
            "Not examined / essential unknowns (reason):",
            "git diff HEAD --stat",
            "git status --porcelain -uall",
            "git hash-object -t tree /dev/null",
            'BASE=$(git merge-base HEAD "$RELEASED") || exit 1',
            "the coordinator confirms an unchanged worktree afterward",
            "Outside git, list exact artifact",
            "contradictory clauses across sections",
            "silently dropped obligations at handoffs",
            "3 remediation rounds",
            "2 rounds without new evidence",
            ">80% context pressure",
        ):
            with self.subTest(review_marker=marker):
                self.assertIn(marker, review)
        for retired in ("Never review another family's work", "Scope who-decided writes", '(or "$RELEASED...HEAD")'):
            self.assertNotIn(retired, review)
        self.assertIn("Clear only with no CRITICAL/HIGH of any age and no INTRODUCED MEDIUM", contract)
        self.assertNotIn("WARN — fix first", contract)
        self.assertNotIn("Approve only with no CRITICAL/HIGH (security review also blocks HIGH)", contract)
        for name in ("reviewer.md", "auditor.md"):
            agent = " ".join((install.AGENTS_DIR / name).read_text(encoding="utf-8").split())
            with self.subTest(agent=name):
                self.assertIn("CRITICAL and HIGH (any age) and INTRODUCED MEDIUM block", agent)
                self.assertIn("PRE-EXISTING MEDIUM defers with a reason and revisit trigger", agent)
                for stale in ("HIGH should fix", "MEDIUM needs a ", "no unresolved CRITICAL/HIGH defects"):
                    self.assertNotIn(stale, agent)

    def test_review_companion_pins_both_engines(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")
        review = (install.CONTRACT_DIR / "review.md").read_text(encoding="utf-8")

        self.assertIn("review.md", install.COMPANIONS)
        self.assertIn("`review.md`", contract)
        self.assertIn("`review.md`", skill)
        for marker in (
            "agreement engine",
            "five elements",
            "feasible execution",
            "observable consequence",
            "counterargument",
            "Coverage:",
            "fresh subagent",
            "never saw the build",
            "read-only",
            "no INTRODUCED finding above Low",
            "Rerun the tests a fix touches",
            "INTRODUCED",
            "pre-existing",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, review)

    def test_review_agents_ship_as_subagent_definitions(self) -> None:
        review = (install.CONTRACT_DIR / "review.md").read_text(encoding="utf-8")
        contract = AGENTS.read_text(encoding="utf-8")
        names = {path.stem for path in install.AGENTS_DIR.glob("*.md")}
        read_only = {"reviewer", "review-finder", "auditor"}

        self.assertEqual({"reviewer", "review-finder", "auditor", "builder"}, names)
        for path in install.AGENTS_DIR.glob("*.md"):
            rendered = install.render_agent(path, "claude")
            header, body = rendered.split("---")[1], rendered.split("---", 2)[2]
            with self.subTest(agent=path.name):
                self.assertIn(f"name: {path.stem}", header)
                self.assertIn("description:", header)
                self.assertNotIn("access:", header)
                if path.stem in read_only:
                    self.assertIn("Read-only", body)
                    self.assertNotIn("Edit", header)
                else:
                    self.assertIn("Edit", header)
                    self.assertIn("Write", header)
                    self.assertIn("git commit", body)
                    self.assertIn("WRITES", body)
                    self.assertIn("REASON:", body)
        for role in ("`reviewer`", "`review-finder`", "`auditor`", "`builder`"):
            self.assertIn(role, contract)
        self.assertIn("installed definition", contract)
        self.assertIn("review-finder", review)
        self.assertNotIn("headless", contract)
        self.assertNotIn("headless", review)

    def test_the_installed_contract_does_not_point_at_repo_internal_paths(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        review = (install.CONTRACT_DIR / "review.md").read_text(encoding="utf-8")
        codedna = (install.CONTRACT_DIR / "codedna.md").read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")

        for name, text in (
            ("AGENTS.md", contract),
            ("review.md", review),
            ("codedna.md", codedna),
            ("SKILL.md", skill),
        ):
            for internal in ("contract/agents", "source repository"):
                with self.subTest(file=name, internal=internal):
                    self.assertNotIn(internal, text)
        self.assertNotIn("install.py", review)
        self.assertNotIn("this repository, `.agents/skills", contract)
        self.assertIn("installed beside this contract", contract)

    def test_shipped_surfaces_name_no_installer_or_source_checkout(self) -> None:
        root = install.CONTRACT_DIR.parent
        shipped = [
            *(install.CONTRACT_DIR / name for name in install.COMPANIONS),
            *(sorted(install.AGENTS_DIR.glob("*.md"))),
            *(skill / "SKILL.md" for skill in install.SKILL_DIRS),
            install.CONTRACT_DIR / "AGENTS.md",
        ]

        for path in shipped:
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertNotIn("lowheat", text)
                self.assertNotIn("install.py", text)
                self.assertNotIn("contract/agents", text)
                self.assertNotIn("sync_contract_mirror", text)
                self.assertNotIn("--scope project --root", text)

    def test_shipped_surfaces_do_not_name_specific_agent_clis(self) -> None:
        shipped = [
            *(install.CONTRACT_DIR / name for name in ("AGENTS.md", "loop.md", "review.md")),
            *(skill / "SKILL.md" for skill in install.SKILL_DIRS),
        ]

        for path in shipped:
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                for phrase in (
                    "external CLI",
                    "second CLI",
                    "shelling out",
                    "another AI CLI",
                    "another AI harness",
                ):
                    self.assertNotIn(phrase, text)

    def test_review_companion_pins_the_model_panel(self) -> None:
        raw = (install.CONTRACT_DIR / "review.md").read_text(encoding="utf-8")
        review = " ".join(raw.split())
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")

        self.assertIn("### Model panel", raw)
        for marker in (
            "byte-identical",
            "Members never see each other",
            "A panel is one round, not three",
            "not by counting votes",
            "returns nothing usable is a failed member",
            "read-only subagents",
            "`auditor`",
            "every flow still gets every",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, review)
        self.assertIn("Model panel", contract)
        self.assertIn("Model panel", skill)
        self.assertIn("read-only subagent's body", contract)
        self.assertIn("`review-finder`, or `auditor` body plus", skill)

    def test_a_panel_prompt_carries_the_definition_body_for_both_agents(self) -> None:
        review = " ".join((install.CONTRACT_DIR / "review.md").read_text(encoding="utf-8").split())

        self.assertIn("that agent's full definition body", review)
        self.assertIn("for `review-finder` it names the flow", review)
        self.assertIn("**Naming the models.**", review)
        self.assertIn("Pick one provider that the session can already reach", review)
        self.assertIn("Name each id as the catalog prints it", review)
        self.assertNotIn("the `reviewer` body plus", review)

    def test_panel_naming_dispatches_catalog_ids_and_bans_no_alias_set(self) -> None:
        review = " ".join((install.CONTRACT_DIR / "review.md").read_text(encoding="utf-8").split())

        self.assertIn("Do not hard-code a provider", review)
        self.assertNotIn("personal aliases", review)
        self.assertIn("bare alias when it prints bare", review)
        self.assertIn("qualify it with the provider prefix or drop", review)
        self.assertIn("a name the catalog does not serve is not a member", review)
        self.assertIn("swap one member out", review)
        self.assertIn("say the panel spans two families", review)
        for alias in ("opus-model", "sonnet-model", "haiku-model"):
            with self.subTest(alias=alias):
                self.assertNotIn(alias, review)
        for private in ("nexrouter", "9router", "127.0.0.1", "baseURL"):
            with self.subTest(private=private):
                self.assertNotIn(private, review)

    def test_a_pinned_model_in_the_definition_would_collapse_the_panel(self) -> None:
        for path in install.AGENTS_DIR.glob("*.md"):
            fields = install.render_agent(path).split("---")[1]
            with self.subTest(agent=path.name):
                self.assertNotIn("model:", fields)

    def test_agent_rendering_matches_each_harness_shape(self) -> None:
        source = install.AGENTS_DIR / "reviewer.md"

        claude = install.render_agent(source, "claude")
        self.assertIn("tools: Bash, Read, Grep, Glob", claude.split("---")[1])
        self.assertIn("mode: subagent", install.render_agent(source, "opencode"))
        grok = install.render_agent(source, "grok").split("---")[1]
        self.assertIn("  - bash", grok)
        self.assertIn("disallowedTools:", grok)
        self.assertIn("  - search_replace", grok)
        self.assertNotIn("readonly: true", grok)
        self.assertNotIn("shell_command", grok)
        self.assertNotIn("write_file", grok)
        factory = install.render_agent(source, "factory").split("---")[1]
        self.assertIn("tools:\n  - Read\n  - LS\n  - Grep\n  - Glob\n  - Execute", factory)
        self.assertNotIn("  - Edit", factory)
        self.assertNotIn("  - Create", factory)
        self.assertIn(
            "  - run_shell_command", install.render_agent(source, "gemini").split("---")[1]
        )
        codex = install.render_agent(source, "codex")
        self.assertTrue(codex.startswith('name = "reviewer"\n'))
        self.assertIn('sandbox_mode = "read-only"', codex)
        self.assertIn("developer_instructions = '''", codex)
        self.assertEqual(
            {"reviewer.toml", "review-finder.toml", "auditor.toml", "builder.toml"},
            set(install.render_agents(install.SPEC_BY_NAME["codex"], install.AGENTS_DIR)),
        )
        self.assertEqual({}, install.render_agents(install.SPEC_BY_NAME["pi"], install.AGENTS_DIR))

    def test_workspace_write_agent_renders_write_tools_per_harness(self) -> None:
        source = install.AGENTS_DIR / "builder.md"

        claude = install.render_agent(source, "claude").split("---")[1]
        self.assertIn("tools: Bash, Read, Edit, Write, Grep, Glob", claude)
        self.assertNotIn("access:", claude)
        self.assertIn("edit: allow", install.render_agent(source, "opencode").split("---")[1])
        grok = install.render_agent(source, "grok").split("---")[1]
        self.assertNotIn("disallowedTools:", grok)
        self.assertIn("  - bash", grok)
        self.assertIn("  - search_replace", grok)
        factory = install.render_agent(source, "factory").split("---")[1]
        self.assertIn("tools:\n  - Read\n  - LS\n  - Edit\n  - Create\n  - Grep\n  - Glob\n  - Execute", factory)
        commandcode = install.render_agent(source, "commandcode").split("---")[1]
        self.assertIn("edit_file", commandcode)
        gemini = install.render_agent(source, "gemini").split("---")[1]
        self.assertIn("  - write_file", gemini)
        self.assertIn("  - replace", gemini)
        codex = install.render_agent(source, "codex")
        self.assertIn('sandbox_mode = "workspace-write"', codex)

    def test_a_malformed_agent_file_is_refused(self) -> None:
        cases = {
            "no-block.md": "name: reviewer\n",
            "unclosed.md": "---\nname: reviewer\n",
            "nameless.md": "---\ndescription: no name here\n---\nbody\n",
            "bad-access.md": "---\nname: builder\naccess: root\n---\nbody\n",
        }

        for filename, text in cases.items():
            path = Path(self._tmp()) / filename
            path.write_text(text, encoding="utf-8")
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError):
                    install.render_agent(path)

    def test_codex_render_survives_quotes_in_frontmatter(self) -> None:
        import tomllib

        path = Path(self._tmp()) / "quoted.md"
        path.write_text(
            '---\nname: reviewer\ndescription: has "quotes" and a \\ backslash\n---\nbody\n',
            encoding="utf-8",
        )

        data = tomllib.loads(install.render_agent(path, "codex"))
        self.assertEqual("reviewer", data["name"])
        self.assertIn('"quotes"', data["description"])
        self.assertEqual("body\n", data["developer_instructions"])

    def test_a_body_that_breaks_codex_toml_is_refused(self) -> None:
        path = Path(self._tmp()) / "triple.md"
        path.write_text("---\nname: reviewer\n---\nUse ''' fences.\n", encoding="utf-8")

        self.assertIn("Use", install.render_agent(path, "claude"))
        with self.assertRaises(ValueError):
            install.render_agent(path, "codex")

    def test_a_body_with_double_quotes_is_fine_in_codex(self) -> None:
        path = Path(self._tmp()) / "dquotes.md"
        path.write_text('---\nname: reviewer\n---\nUse """ fences.\n', encoding="utf-8")

        self.assertIn("USE", install.render_agent(path, "codex").upper())

    def test_every_rendered_agent_parses_in_its_own_format(self) -> None:
        import tomllib

        expected_sandbox = {
            "reviewer": "read-only",
            "review-finder": "read-only",
            "auditor": "read-only",
            "builder": "workspace-write",
        }
        for path in install.AGENTS_DIR.glob("*.md"):
            with self.subTest(agent=path.name):
                codex = tomllib.loads(install.render_agent(path, "codex"))
                self.assertEqual(expected_sandbox[path.stem], codex["sandbox_mode"])
                self.assertTrue(codex["developer_instructions"].strip())
                header = install.render_agent(path, "claude").split("---")[1]
                self.assertIn(f"name: {path.stem}", header)

    def _tmp(self) -> str:
        import tempfile

        directory = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(directory, ignore_errors=True))
        return directory

    def test_review_standards_point_to_the_companion(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")

        for text in (contract, skill):
            self.assertIn("agreement", text)
            self.assertIn("fresh", text)
            self.assertIn("refut", text)

    def test_codedna_checker_is_documented(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        codedna = (install.CONTRACT_DIR / "codedna.md").read_text(encoding="utf-8")
        mirror = (install.SKILL_DIR / "references" / "codedna.md").read_text(
            encoding="utf-8"
        )

        self.assertIn("skill ships its own read-only checker", contract)
        for text in (codedna, mirror):
            self.assertIn("read-only checker", text)
        self.assertNotIn("There is no binary, validator", contract)

    def test_codedna_companion_matches_checker_contract(self) -> None:
        import importlib.util

        spec_path = install.SKILL_DIR / "scripts" / "codedna_spec.py"
        spec = importlib.util.spec_from_file_location("codedna_spec_guard", spec_path)
        assert spec is not None and spec.loader is not None
        codedna_spec = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(codedna_spec)
        codedna = (install.CONTRACT_DIR / "codedna.md").read_text(encoding="utf-8")
        contract = AGENTS.read_text(encoding="utf-8")

        for marker in (
            "## Checker (`codedna_check.py`)",
            f"**{len(codedna_spec.SOURCE_SUFFIXES)}**",
            "bare wrapped continuation lines",
            "title line within\nthe first 40 lines",
            "`--root ROOT`",
            "`--skip-content`",
            "`--exclude NAME`",
            "`0` clean, `1` one or more findings, `2` missing path",
            f"{len(codedna_spec.DEFAULT_IGNORED_DIRS)} default directories",
            f"{len(codedna_spec.TOOL_OWNED_DIRS)} tool-owned dot-directories",
            "heredocs outside shell (Ruby, Perl, PHP)",
            "single-line `/++` in D",
            "`/** ... */` block doc comments",
            "Rules: check the amount",
            "generic fallback profile",
        ):
            with self.subTest(codedna_marker=marker):
                self.assertIn(marker, codedna)
        self.assertIn("registered line\n  doc-comment markers", contract)
        self.assertIn("Python docstrings are still checked", contract)
        self.assertNotIn("user-visible docstrings are\n  exempt", contract)
        for retired in (
            "ZiVPN",
            "indented beneath `agent:`",
            "and the earlier suffix set",
            "`rules: check the amount`",
            "PowerShell) may still scan",
        ):
            with self.subTest(retired=retired):
                self.assertNotIn(retired, codedna)

    def test_comment_audit_categories_and_homes_are_pinned(self) -> None:
        codedna = (install.CONTRACT_DIR / "codedna.md").read_text(encoding="utf-8")
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")
        root = install.CONTRACT_DIR.parent

        labels = ("Tautology", "Excuse", "Stale", "Decision Record")
        for label in labels:
            with self.subTest(label=label):
                self.assertIn(label, codedna)
                self.assertIn(label, contract)
                self.assertIn(label, skill)
        for name, text in (("codedna.md", codedna), ("AGENTS.md", contract), ("SKILL.md", skill)):
            audit = text.split("Comment audit", 1)[1]
            positions = [audit.index(label) for label in labels]
            with self.subTest(order_in=name):
                self.assertEqual(sorted(positions), positions)
        for marker in (
            "docs/adr/",
            "docs/comment-debt.md",
            "earlier one",
            "**same** change",
            "Grading examples",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, codedna)
        for retired in (
            "comment_budget.py",
            "comment-budget.json",
            "delete-comment",
            "budget script",
            "shrinking or flat",
        ):
            for name, text in (("AGENTS.md", contract), ("codedna.md", codedna), ("SKILL.md", skill)):
                with self.subTest(retired=retired, file=name):
                    self.assertNotIn(retired, text)
        self.assertFalse((root / ".github" / "workflows" / "ci.yml").exists())
        self.assertFalse((install.SKILLS_DIR / "delete-comment").exists())
        self.assertFalse((install.SKILL_DIR / "scripts" / "comment_budget.py").exists())
        self.assertFalse((root / "docs" / "comment-budget.json").exists())
        self.assertFalse((root / "docs" / "comment-debt.md").exists())
        self.assertTrue((root / "docs" / "adr" / "README.md").is_file())
        self.assertTrue((root / "docs" / "adr" / "0000-template.md").is_file())
        self.assertTrue((root / "docs" / "adr" / "0001-comments-are-codedna-only.md").is_file())
        self.assertTrue((root / "docs" / "adr" / "0002-comment-audit-is-prose-in-codedna.md").is_file())

    def test_commit_format_accepts_an_optional_scope(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")

        for text in (contract, skill):
            self.assertIn("<type>(<scope>): <description>", text)
        self.assertIn("The scope is optional", contract)
        self.assertIn("the scope is optional", skill)

    def test_contract_and_skill_carry_bootstrap_gates(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")

        for marker in ("Session bootstrap", "RTK gate", "Compliance record"):
            self.assertIn(marker, contract)
        for marker in ("Startup gate", "RTK gate", "Compliance record"):
            self.assertIn(marker, skill)
        self.assertIn("before any task tool call", contract)
        self.assertIn("before any task tool call", skill)
        self.assertIn("functions or blocks you edit", contract)
        self.assertIn("path-dynamic or privileged file system operations", contract)
        self.assertIn("MANDATORY", skill.split("---", 2)[1])

    def test_skill_reference_paths_exist(self) -> None:
        self.assertEqual(4, len(install.SKILL_DIRS))
        for skill_dir in install.SKILL_DIRS:
            text = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
            named = set(re.findall(r"(?:references/[\w.-]+\.md|scripts/[\w.-]+\.py)", text))
            with self.subTest(skill=skill_dir.name):
                self.assertTrue(named, f"{skill_dir.name} names no local references or scripts")
                for rel in sorted(named):
                    self.assertTrue((skill_dir / rel).is_file(), f"{skill_dir.name}/{rel} missing")

    def test_contract_and_skill_enable_autonomous_execution(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")

        for text in (contract, skill):
            self.assertIn("Do not end Turn 1", text)
            self.assertIn("author/coordinator", text)
        self.assertIn("Execute end-to-end without pausing", contract)
        self.assertIn("Execute end-to-end without pausing", skill)

    def test_session_bootstrap_is_two_steps(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")
        bootstrap = contract.split("### Session bootstrap", 1)[1].split("## Operating", 1)[0]

        self.assertIn("1. **Load `agents-contract`.**", bootstrap)
        self.assertIn("2. **State task size**", bootstrap)
        self.assertNotIn("3. **", bootstrap)
        for text in (contract, skill):
            self.assertNotIn("Check installed surfaces", text)
            self.assertNotIn("refresh check", text)

    def test_reviewer_resolves_base_without_empty_released_bug(self) -> None:
        review = (install.CONTRACT_DIR / "review.md").read_text(encoding="utf-8")
        reviewer = (install.AGENTS_DIR / "reviewer.md").read_text(encoding="utf-8")

        self.assertNotIn("--subject HEAD", review)
        self.assertIn("HEAD..HEAD", review)
        self.assertIn("HEAD..HEAD", reviewer)
        self.assertIn("define_subagent", review)
        self.assertIn("Review: unavailable", review)

    def test_rtk_and_continue_avoid_autonomous_traps(self) -> None:
        rtk = (install.CONTRACT_DIR / "RTK.md").read_text(encoding="utf-8")
        semble = (install.CONTRACT_DIR / "semble.md").read_text(encoding="utf-8")
        cont = (install.CONTRACT_DIR / "continue.md").read_text(encoding="utf-8")

        self.assertIn("1.3.0", rtk)
        self.assertIn("rtk gain --text", rtk)
        self.assertIn("0.8.0", semble)
        self.assertNotIn("and the companion files it names", cont)
        self.assertIn("only the companion files the current task needs", cont)

    def test_rtk_companion_tracks_1_3_0_surface(self) -> None:
        rtk = (install.CONTRACT_DIR / "RTK.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")

        for marker in (
            "1.3.0",
            "rtk nix search",
            "rtk terraform plan",
            "rtk tofu plan",
            "rtk ansible-playbook",
            "rtk helm list",
            "rtk make",
            "rtk git ls-tree",
            "rtk format --check .",
            "Compact local branches",
            "--from N | --lines N",
            "--grep <re>",
            "--pipeline <NAME>",
            "--shadow",
            "per-file `--max-count`",
            "built-in or project-local TOML filters",
            "exit `0`/`3` = filtered, `1` = no filter",
            "empty stdout defers",
        ):
            with self.subTest(rtk_marker=marker):
                self.assertIn(marker, rtk)
        self.assertIn("1.3.0", readme)
        self.assertNotIn("current, local, remote", rtk)
        self.assertNotIn("rtk format .", rtk)
        self.assertNotIn("while tracking savings", rtk)
        self.assertNotIn("--from N --lines N", rtk)
        for name, text in (("RTK.md", rtk), ("README.md", readme)):
            with self.subTest(file=name):
                self.assertNotIn("1.2.1", text)

    def test_semble_companion_tracks_0_8_mcp_and_subagent(self) -> None:
        semble = (install.CONTRACT_DIR / "semble.md").read_text(encoding="utf-8")
        contract = AGENTS.read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")

        for marker in (
            "0.8.0",
            "semble-search",
            "semble_search",
            "--type mcp subagent",
            "clear {all,index,savings,orphans}",
            "semble clear index",
            "semble clear orphans",
            "Bare `semble clear` exits 2",
            "max_snippet_lines=10",
            "--http --port 8000",
            "SEMBLE_MCP_IDLE_TIMEOUT",
            "./service-a ../service-b",
        ):
            with self.subTest(semble_marker=marker):
                self.assertIn(marker, semble)
        for name, text in (("AGENTS.md", contract), ("README.md", readme)):
            for marker in ("`semble-search`", "`semble_search`"):
                with self.subTest(file=name, marker=marker):
                    self.assertIn(marker, text)
        self.assertIn("Semble MCP → Semble subagent/CLI", skill)
        self.assertIn("0.8.0", readme)
        self.assertIn("--type mcp subagent", readme)
        self.assertNotIn("`semble clear`", readme)
        for name, text in (("semble.md", semble), ("README.md", readme)):
            with self.subTest(file=name):
                self.assertNotIn("0.7.3", text)

    def test_autonomous_workflow_skills_ship_without_external_clis_or_repo_paths(self) -> None:
        expected = (
            "agents-contract",
            "agent-teams-contract",
            "ship-check-contract",
            "session-continuity-contract",
        )
        contract = AGENTS.read_text(encoding="utf-8")
        loop = (install.CONTRACT_DIR / "loop.md").read_text(encoding="utf-8")

        self.assertEqual(set(expected), {path.name for path in install.SKILL_DIRS})
        for name in expected[1:]:
            text = (install.SKILLS_DIR / name / "SKILL.md").read_text(encoding="utf-8")
            with self.subTest(skill=name):
                self.assertIn(f"name: {name}", text.split("---", 2)[1])
                self.assertIn(f"`{name}`", contract)
                self.assertIn(f"`{name}`", loop)
                self.assertNotIn("contract/agents", text)
                self.assertNotIn("codex exec", text)
                self.assertNotIn("claude -p", text)
        self.assertIn("Autonomous delegation (native subagents)", loop)
        self.assertIn("phuryn/product-engineering", contract)
        ship = (install.SKILLS_DIR / "ship-check-contract" / "SKILL.md").read_text(encoding="utf-8")
        for marker in (
            "intended-vs-implemented",
            "security-static",
            "performance-static",
            "release-gate",
            "HEAD..HEAD",
            "git diff HEAD --stat",
        ):
            self.assertIn(marker, ship)
        auditor = (install.AGENTS_DIR / "auditor.md").read_text(encoding="utf-8")
        self.assertIn("git diff HEAD --stat", auditor)
        for source in sorted(install.AGENTS_DIR.glob("*.md")):
            mirror = install.TEAM_SKILL_DIR / "references" / source.name
            with self.subTest(agent_reference=source.name):
                self.assertEqual(source.read_bytes(), mirror.read_bytes())
        continuity = (install.SKILLS_DIR / "session-continuity-contract" / "SKILL.md").read_text(encoding="utf-8")
        for marker in ("RULES.md", "CodeDNA", "Handover Status:", "no separate tracked ledger"):
            self.assertIn(marker, continuity)

    def test_every_skill_manifest_has_closed_frontmatter_and_sdo_triggers(self) -> None:
        for skill_dir in install.SKILL_DIRS:
            manifest = skill_dir / "SKILL.md"
            text = manifest.read_text(encoding="utf-8")
            with self.subTest(skill=skill_dir.name):
                install.validate_skill(manifest)
                self.assertTrue(text.startswith("---\n"))
                parts = text.split("\n---\n", 1)
                self.assertEqual(2, len(parts), f"{manifest.name} frontmatter is unclosed")
                fields = {
                    line.partition(":")[0].strip(): line.partition(":")[2].strip()
                    for line in parts[0].splitlines()[1:]
                    if ":" in line
                }
                self.assertEqual(skill_dir.name, fields.get("name"))
                description = fields.get("description", "")
                self.assertTrue(description)
                self.assertLessEqual(len(description), 500)
                if skill_dir.name == "agents-contract":
                    self.assertTrue(description.startswith("MANDATORY"))
                    self.assertIn("Use before", description)
                else:
                    self.assertTrue(description.startswith("Use when "), description)

    def test_contract_routes_orchestration_in_routing_table_and_work_loop(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        how_to_use = contract.split("## How to use this file", 1)[1].split("## Operating Principles", 1)[0]
        work_loop = contract.split("## The Work Loop", 1)[1].split("## Engineering Standards", 1)[0]

        for name in ("`agent-teams-contract`", "`ship-check-contract`", "`session-continuity-contract`", "`builder`", "`auditor`", "`reviewer`", "`review-finder`"):
            with self.subTest(router_entry=name):
                self.assertIn(name, how_to_use)
        for name in ("`agent-teams-contract`", "`ship-check-contract`", "`session-continuity-contract`", "`builder`", "`reviewer`"):
            with self.subTest(loop_entry=name):
                self.assertIn(name, work_loop)

    def test_canonical_subagents_carry_explicit_access_and_control_reporting(self) -> None:
        expected_access = {
            "reviewer": "read-only",
            "review-finder": "read-only",
            "auditor": "read-only",
            "builder": "workspace-write",
        }
        for name, access in expected_access.items():
            text = (install.AGENTS_DIR / f"{name}.md").read_text(encoding="utf-8")
            header, body = text.split("\n---\n", 1)
            with self.subTest(agent=name):
                self.assertIn(f"access: {access}", header)
                if access == "read-only":
                    self.assertIn("Read-only controls:", body)
                    self.assertIn("INTRODUCED", body)
                    self.assertIn("PRE-EXISTING", body)
                else:
                    self.assertIn("codedna_check.py", body)
                    self.assertIn("CodeDNA", body)

    def test_agents_contract_skill_stays_on_diet_and_routes_companions(self) -> None:
        raw = SKILL.read_bytes()
        text = raw.decode("utf-8")

        self.assertLessEqual(len(raw), 8_500)
        for target in (
            "references/contract.md",
            "references/codedna.md",
            "references/commands.md",
            "references/semble.md",
            "references/caveman.md",
            "references/ponytail.md",
            "references/loop.md",
            "references/review.md",
        ):
            with self.subTest(reference=target):
                self.assertIn(target, text)
        for workflow in ("`agent-teams-contract`", "`ship-check-contract`", "`session-continuity-contract`"):
            self.assertIn(workflow, text)

    def test_contract_supports_engineering_and_general_usage_with_concise_default(self) -> None:
        contract = AGENTS.read_text(encoding="utf-8")
        caveman = (install.CONTRACT_DIR / "caveman.md").read_text(encoding="utf-8")
        skill = SKILL.read_text(encoding="utf-8")

        for marker in (
            "software engineering and general work",
            "- **trivial**",
            "### Think before acting",
            "4. **Execute & verify.**",
            "Default **concise plain prose**",
            "opt-in terse mode",
            "Apply these standards whenever reading, writing, reviewing, or testing code or",
            "for non-code writing, research, or general work, apply the",
        ):
            with self.subTest(contract_marker=marker):
                self.assertIn(marker, contract)
        for marker in (
            "Concise plain prose is this contract's default communication style",
            "Caveman is an **explicit opt-in**",
            "returns to concise plain prose",
        ):
            with self.subTest(caveman_marker=marker):
                self.assertIn(marker, caveman)
        for marker in (
            "engineering and general work",
            "**Trivial lane:**",
            "Concise plain prose by default",
            "Load `references/caveman.md` only when opted in",
            "(code tasks)",
        ):
            with self.subTest(skill_marker=marker):
                self.assertIn(marker, skill)

    def test_caveman_companion_stays_text_only_without_skill_or_binary(self) -> None:
        caveman_path = install.CONTRACT_DIR / "caveman.md"
        caveman = caveman_path.read_text(encoding="utf-8")
        contract = AGENTS.read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")

        self.assertLessEqual(len(caveman_path.read_bytes()), 8_000)
        for marker in (
            "## The one rule: substance never drops",
            "## Reply rules",
            "## Modes",
            "## Boundaries and auto-clarity",
            "## Pre-send check",
            "## Commit messages",
            "## Review findings",
            "`caveman mode`",
            "`caveman ultra`",
            "`stop caveman`",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, caveman)
        for marker in ("`caveman mode`", "`caveman ultra`", "`stop caveman`"):
            with self.subTest(contract_marker=marker):
                self.assertIn(marker, contract)
        retired = (
            "@caveman-ai/cli",
            "caveman shrink",
            "caveman browse",
            "caveman setup",
            "caveman cloud",
            "caveman telemetry",
            "caveman-commit",
            "caveman-review",
            "JuliusBrussee/caveman -g",
            "caveman@caveman",
            "megacave",
            "wenyan",
            "optional layer",
            "optional read-compression layer",
        )
        for name, text in (("caveman.md", caveman), ("AGENTS.md", contract), ("README.md", readme)):
            with self.subTest(file=name, retired="/caveman slash trigger"):
                self.assertNotRegex(text, r"(?<![A-Za-z0-9_.-])/caveman\b")
            for phrase in retired:
                with self.subTest(file=name, retired=phrase):
                    self.assertNotIn(phrase, text)

    def test_ponytail_companion_stays_text_only_without_skill_or_binary(self) -> None:
        ponytail_path = install.CONTRACT_DIR / "ponytail.md"
        ponytail = ponytail_path.read_text(encoding="utf-8")
        contract = AGENTS.read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")

        self.assertLessEqual(len(ponytail_path.read_bytes()), 6_000)
        for marker in (
            "## The ladder",
            "## Rules",
            "## Never lazy about",
            "## Bugs: root cause, once",
            "## The check",
            "## Deliberate shortcuts live in CodeDNA",
            "## Levels",
            "## The disclosure line",
            "`ponytail lite`",
            "`ponytail full`",
            "`ponytail ultra`",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, ponytail)
        retired = (
            "marketplace add DietrichGebert/ponytail",
            "ponytail@ponytail",
            "@dietrichgebert/ponytail",
            "skills/ponytail/SKILL.md",
            "PONYTAIL_DEFAULT_MODE",
            ".config/ponytail",
            "trust its hooks",
            "Opus 5.5",
        )
        for marker in ("`ponytail lite`", "`ponytail full`", "`ponytail ultra`"):
            with self.subTest(contract_marker=marker):
                self.assertIn(marker, contract)
        for name, text in (("ponytail.md", ponytail), ("AGENTS.md", contract), ("README.md", readme)):
            with self.subTest(file=name, retired="/ponytail slash trigger"):
                self.assertNotRegex(text, r"(?<![A-Za-z0-9_.-])/ponytail\b")
            for phrase in retired:
                with self.subTest(file=name, retired=phrase):
                    self.assertNotIn(phrase, text)

    def test_skill_manifests_carry_agent_skills_metadata_and_version_parity(self) -> None:
        project_version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
            "project"
        ]["version"]
        self.assertEqual("1.0.0", project_version)
        self.assertEqual(4, len(install.SKILL_DIRS))
        for skill_dir in install.SKILL_DIRS:
            manifest = skill_dir / "SKILL.md"
            with self.subTest(skill=skill_dir.name):
                fields, _ = install._parse_frontmatter(manifest)
                self.assertEqual("MIT", fields.get("license"))
                self.assertEqual("malikshi", fields.get("metadata.author"))
                self.assertEqual("1.0.0", fields.get("metadata.version"))
                self.assertEqual(project_version, fields.get("metadata.version"))

    def test_claude_and_codex_plugin_manifests_and_agents_are_production_ready(self) -> None:
        pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
        claude_plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        claude_market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        codex_plugin = json.loads((ROOT / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
        codex_market = json.loads((ROOT / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8"))
        c_entry, x_entry = claude_market["plugins"][0], codex_market["plugins"][0]

        for label, item in (
            ("pyproject", pyproject), ("claude_plugin", claude_plugin), ("claude_market", claude_market),
            ("claude_entry", c_entry), ("codex_plugin", codex_plugin), ("codex_market", codex_market),
            ("codex_entry", x_entry),
        ):
            self.assertEqual("lowheat", item["name"], label)
        for label, item in (("pyproject", pyproject), ("claude_plugin", claude_plugin), ("claude_entry", c_entry), ("codex_plugin", codex_plugin)):
            self.assertEqual("1.0.0", item["version"], label)
        for label, item in (("claude_plugin", claude_plugin), ("claude_entry", c_entry), ("codex_plugin", codex_plugin)):
            self.assertEqual("MIT", item["license"], label)

        self.assertEqual("./.agents/skills", claude_plugin["skills"])
        self.assertNotIn("agents", claude_plugin)
        self.assertNotIn("hooks", claude_plugin)
        self.assertTrue(claude_market["metadata"]["description"].strip())
        self.assertEqual("./", c_entry["source"])

        expected_agents = {"auditor.md", "builder.md", "review-finder.md", "reviewer.md"}
        self.assertEqual(expected_agents, {p.name for p in install.PLUGIN_AGENTS_DIR.glob("*.md")})
        for source in sorted(install.AGENTS_DIR.glob("*.md")):
            expected = install.render_agent(source, "claude").encode("utf-8")
            self.assertEqual(expected, (install.PLUGIN_AGENTS_DIR / source.name).read_bytes(), source.name)

        self.assertEqual("./.agents/skills/", codex_plugin["skills"])
        self.assertNotIn("hooks", codex_plugin)
        self.assertTrue(codex_plugin["interface"]["displayName"].strip())
        self.assertEqual({"source": "local", "path": "./"}, x_entry["source"])

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for snippet in ("/plugin install lowheat --marketplace malikshi/lowheat", "npx skills add malikshi/lowheat", "codex plugin"):
            self.assertIn(snippet, readme)
        adr = "0003-multi-platform-plugin-and-skill-packaging.md"
        self.assertTrue((ROOT / "docs" / "adr" / adr).is_file())
        self.assertIn(adr, (ROOT / "docs" / "adr" / "README.md").read_text(encoding="utf-8"))

    def test_workflow_skills_cover_context_firewall_stage_gating_and_resume(self) -> None:
        teams = (install.SKILLS_DIR / "agent-teams-contract" / "SKILL.md").read_text(encoding="utf-8")
        ship = (install.SKILLS_DIR / "ship-check-contract" / "SKILL.md").read_text(encoding="utf-8")
        continuity = (install.SKILLS_DIR / "session-continuity-contract" / "SKILL.md").read_text(encoding="utf-8")

        for role in ("`builder`", "`auditor`", "`reviewer`", "`review-finder`"):
            self.assertIn(role, teams.split("Inline fallback contracts", 1)[1].split("## 2.", 1)[0])
        self.assertIn("Context firewall", teams)
        self.assertIn("git status --porcelain", teams)
        self.assertIn("workspace-write", ship)
        self.assertIn("read-only", ship)
        self.assertIn("Resume", continuity)
        self.assertIn("Rejected Attempts", continuity)

    def test_install_module_functions_fit_line_cap_and_record_file_exemption(self) -> None:
        import ast

        source_path = ROOT / "install.py"
        text = source_path.read_text(encoding="utf-8")
        tree = ast.parse(text, filename=str(source_path))

        self.assertIn("message:", text.split('"""', 2)[1])
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                span = (node.end_lineno or node.lineno) - node.lineno + 1
                with self.subTest(function=node.name):
                    self.assertLess(span, 50, f"{node.name} is {span} lines (>=50)")


if __name__ == "__main__":
    unittest.main()
