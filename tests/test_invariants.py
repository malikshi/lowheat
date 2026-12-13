"""Structural invariants for the v2 lowheat contract, agents, and skills."""

from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT))
import build  # noqa: E402
import install  # noqa: E402

BYTE_BUDGETS: dict[str, int] = {
    "contract/AGENTS.md": 6000,
    "contract/loop.md": 3500,
    "contract/review.md": 4500,
    "contract/agents/builder.md": 1500,
    "contract/agents/reviewer.md": 1500,
    "contract/agents/auditor.md": 1500,
    ".agents/skills/agents-contract/SKILL.md": 2500,
    ".agents/skills/ship-check-contract/SKILL.md": 2500,
    "README.md": 8000,
    "HARNESSES.md": 4000,
}

REF_RE = re.compile(r"`(references/[A-Za-z0-9._/-]+)`")
VERSION_RE = re.compile(r'^version\s*=\s*"([^"]+)"', re.MULTILINE)
SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def _unquote(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def parse_frontmatter(text: str) -> dict[str, object]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("missing opening --- frontmatter fence")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("unclosed --- frontmatter fence")

    data: dict[str, object] = {}
    nested_key: str | None = None
    for raw in lines[1:end_idx]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if raw.startswith("  ") and nested_key is not None:
            k, sep, v = raw.strip().partition(":")
            if not sep:
                raise ValueError(f"invalid nested line: {raw!r}")
            cast_dict = data[nested_key]
            assert isinstance(cast_dict, dict)
            cast_dict[k.strip()] = _unquote(v)
            continue
        k, sep, v = raw.partition(":")
        if not sep:
            raise ValueError(f"invalid frontmatter line: {raw!r}")
        key = k.strip()
        val = v.strip()
        if not val:
            data[key] = {}
            nested_key = key
        else:
            data[key] = _unquote(val)
            nested_key = None
    return data


class ContractInvariantsTest(unittest.TestCase):
    def test_byte_budgets(self) -> None:
        for rel, limit in BYTE_BUDGETS.items():
            path = REPO_ROOT / rel
            with self.subTest(file=rel):
                self.assertTrue(path.is_file(), f"missing {rel}")
                size = path.stat().st_size
                self.assertLessEqual(size, limit, f"{rel} is {size} B (budget <= {limit} B)")

    def test_no_eager_at_imports(self) -> None:
        text = (REPO_ROOT / "contract/AGENTS.md").read_text(encoding="utf-8")
        bad = [line for line in text.splitlines() if line.strip().startswith("@")]
        self.assertEqual(bad, [], f"eager @-imports forbidden in AGENTS.md: {bad}")

    def test_skill_frontmatter_version_and_references(self) -> None:
        pyproj = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        m = VERSION_RE.search(pyproj)
        assert m is not None
        pkg_version = m.group(1)

        skills_dir = REPO_ROOT / ".agents/skills"
        skill_dirs = sorted(p for p in skills_dir.iterdir() if p.is_dir())
        self.assertEqual([p.name for p in skill_dirs], ["agents-contract", "ship-check-contract"])

        for sdir in skill_dirs:
            skill_md = sdir / "SKILL.md"
            text = skill_md.read_text(encoding="utf-8")
            fm = parse_frontmatter(text)
            self.assertEqual(fm.get("name"), sdir.name)
            self.assertTrue(fm.get("description"))
            meta = fm.get("metadata")
            self.assertIsInstance(meta, dict)
            assert isinstance(meta, dict)
            self.assertEqual(meta.get("version"), pkg_version)
            for match in REF_RE.findall(text):
                self.assertTrue((sdir / match).is_file(), f"broken ref {match} in {sdir.name}")

    def test_skill_frontmatter_spec_compliance(self) -> None:
        for sdir in sorted(p for p in (REPO_ROOT / ".agents/skills").iterdir() if p.is_dir()):
            with self.subTest(skill=sdir.name):
                fm = parse_frontmatter((sdir / "SKILL.md").read_text(encoding="utf-8"))
                name = fm.get("name")
                self.assertIsInstance(name, str)
                assert isinstance(name, str)
                self.assertRegex(name, SKILL_NAME_RE)
                self.assertLessEqual(len(name), 64)
                desc = fm.get("description")
                self.assertIsInstance(desc, str)
                assert isinstance(desc, str)
                self.assertTrue(desc.strip())
                self.assertLessEqual(len(desc), 1024)
                for key in fm:
                    self.assertIn(
                        key, {"name", "description", "license", "compatibility", "allowed-tools", "metadata"}, key
                    )

    def test_agent_frontmatter_and_companion_parity(self) -> None:
        agents_dir = REPO_ROOT / "contract/agents"
        agent_files = sorted(agents_dir.glob("*.md"))
        self.assertEqual([p.stem for p in agent_files], ["auditor", "builder", "reviewer"])

        for path in agent_files:
            fm = parse_frontmatter(path.read_text(encoding="utf-8"))
            self.assertEqual(fm.get("name"), path.stem)
            self.assertTrue(fm.get("description"))
            self.assertIn(fm.get("access"), {"read-only", "workspace-write"})

        disk_companions = tuple(
            sorted(p.name for p in (REPO_ROOT / "contract").glob("*.md") if p.name != "AGENTS.md")
        )
        self.assertEqual(disk_companions, install.COMPANIONS)

    def test_mirrors_in_sync(self) -> None:
        findings = build.sync_mirrors(repo_root=REPO_ROOT, check=True)
        self.assertEqual(findings, [], f"run `python3 scripts/build.py`: {findings}")
        self.assertEqual(install.SKILL_MIRRORS, build.MIRRORS)


if __name__ == "__main__":
    unittest.main()
