"""install.py — Put the contract in front of every harness that reads it.

exports: AGENTS_DIR | COMPANIONS | CONTRACT_DIR | HARNESSES | HOME_DIR | PLUGIN_AGENTS_DIR | SKILL_DIR | SKILLS_DIR | SKILL_DIRS | SPECS | TEAM_SKILL_DIR | HarnessPlan | HarnessSpec | apply_plan | detect | find_conflicts | main | plan_harnesses | plan_project | render_agent | render_agents | render_grok_rules | sync_agent_references | sync_contract_mirror | sync_plugin_agents | sync_skill_companions | uninstall_plan | validate_skill
used_by: README.md → the install section
used_by: tests/test_install.py → AGENTS_DIR, CONTRACT_DIR, HARNESSES, HOME_DIR, SKILL_DIR, SKILL_DIRS, HarnessPlan, apply_plan, detect, find_conflicts, main, plan_harnesses, plan_project, render_agent, render_agents, render_grok_rules, sync_contract_mirror, uninstall_plan, validate_skill [cascade]
used_by: tests/test_docs.py → CONTRACT_DIR, SKILL_DIR, SKILLS_DIR, COMPANIONS, AGENTS_DIR, validate_skill [cascade]
related: contract/AGENTS.md is the source and contract/*.md are its companions.
rules:   Emit per harness from SPECS, never hand-copy. Canonical subagents live in `contract/agents/*.md` as one markdown body with an optional `access:` frontmatter field (`read-only` default, or `workspace-write`); `agent_format` renders that body into each harness's subagent file shape (markdown frontmatter, Gemini tool list, opencode permission block, or Codex TOML), because a definition written for one harness does not load in another. Agents are written, never linked, since the bytes differ per harness, and they are a user-scope surface only: no project agent directory is assumed. A differing existing agent file is user-owned and refused unless --force. AGENTS.md is the thin core and names its companions by bare filename, so every harness receives the contract plus the companions beside it, or as standalone rules where the harness scans a rules directory. User scope symlinks unless a harness refuses links; fx gets regular files and a real skill copy. Project scope copies, refuses symlinked parent directories inside `--root`, and writes through `mkstemp` (`O_EXCL`) so pre-planted `.staged` or directory symlinks never clobber files outside `--root`. Every skill under `.agents/skills` that holds a valid `SKILL.md` (closed YAML frontmatter including 1-level nested mapping blocks, matching `name`, and non-empty `description`, enforced by `validate_skill`) is installed; harnesses with `central_skills` wire `~/.agents/skills/*`, and `--harness auto` includes the central `agents` fallback whenever at least one harness is detected. Syncing mirrors refreshes all 8 `agents-contract` references, sibling skill companion and role references (`sync_agent_references`, `sync_skill_companions`), and Claude plugin agents under `agents/` (`sync_plugin_agents`), and `--check` flags drift across all of them. A broken symlink contributes nothing, so verify every emitted path before reporting success. Never overwrite a file the user owns: a differing regular file or directory is refused unless --force, which replaces it outright. Directory comparisons and copies ignore Python bytecode caches, which tests recreate. User scope links a harness's several rule filenames at ONE target so a harness that dedups by realpath loads the contract once; project scope gets no alias for agy, whose 24,000-byte per-file rule cap and 20,000-token rules budget would otherwise be spent twice. Uninstall (`--uninstall`) removes only paths a plan can prove the installer wrote — a link resolving to its source, a copied file or tree whose bytes still match, or a current or prior rendered agent whose body is unchanged — and reports every other path as kept. Decide every uninstall target's ownership before removing any, because a shared link's removal changes how later links resolve.
agent:   gemini-4-neon | google | 2026-11-27 | eec2bc8a-0dbb-4284-b7f1-f972f688df68 | added read-only and workspace-write agent access profiles for builder and auditor rendering
agent:   gemini-4-carbon | google | 2026-11-27 | 9ec49824-9829-4aa5-b278-4928d5702b9c | hardened strict YAML frontmatter validation, O_EXCL staging, project symlink-parent guards, and central .agents skill fallback
agent:   gemini-4-neon | google | 2026-12-03 | bcc23aea-cf9e-4fae-9fa3-93db28d164e6 | parsed nested YAML frontmatter metadata, synced standalone skill mirrors for *-contract skills, hardened non-UTF-8 checks, and rendered Claude plugin agents under agents/
agent:   unknown | unknown | 2026-12-04 | unknown | added --uninstall for user and project scope, removing only paths whose ownership the plan can prove
agent:   unknown | unknown | 2026-12-04 | unknown | fixed uninstall ordering by deciding every target's ownership before any shared symlink is removed
message: Kept above the 800-line soft ceiling so the zero-dependency bootstrap installer runs as a single standalone script (`python3 install.py`) without an internal package split.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

_HERE = Path(__file__).resolve().parent
CONTRACT_DIR = _HERE / "contract"
AGENTS_DIR = CONTRACT_DIR / "agents"
PLUGIN_AGENTS_DIR = _HERE / "agents"
SKILLS_DIR = _HERE / ".agents" / "skills"
SKILL_DIR = SKILLS_DIR / "agents-contract"
TEAM_SKILL_DIR = SKILLS_DIR / "agent-teams-contract"
COMPANIONS = ("codedna.md", "RTK.md", "semble.md", "caveman.md", "ponytail.md", "loop.md", "review.md")
_COPY_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo")
_AGENT_TOOLS = {
    "read-only": {
        "claude": ["tools: Bash, Read, Grep, Glob"],
        "commandcode": ["tools: shell_command, read_file, read_directory, grep, glob"],
        "factory": [
            "tools:",
            "  - Read",
            "  - LS",
            "  - Grep",
            "  - Glob",
            "  - Execute",
        ],
        "grok": [
            "tools:",
            "  - bash",
            "  - read_file",
            "  - grep_search",
            "  - list_dir",
            "disallowedTools:",
            "  - search_replace",
        ],
        "opencode": ["mode: subagent", "permission:", "  edit: deny", "  bash: allow", "  read: allow"],
        "gemini": ["tools:", "  - run_shell_command", "  - read_file"],
        "plain": [],
    },
    "workspace-write": {
        "claude": ["tools: Bash, Read, Edit, Write, Grep, Glob"],
        "commandcode": ["tools: shell_command, read_file, read_directory, write_file, edit_file, grep, glob"],
        "factory": [
            "tools:",
            "  - Read",
            "  - LS",
            "  - Edit",
            "  - Create",
            "  - Grep",
            "  - Glob",
            "  - Execute",
        ],
        "grok": [
            "tools:",
            "  - bash",
            "  - read_file",
            "  - search_replace",
            "  - grep_search",
            "  - list_dir",
        ],
        "opencode": ["mode: subagent", "permission:", "  edit: allow", "  bash: allow", "  read: allow"],
        "gemini": ["tools:", "  - run_shell_command", "  - read_file", "  - write_file", "  - replace"],
        "plain": [],
    },
}
_AGENT_SUFFIX = {"codex": ".toml"}
_CODEX_SANDBOX = {
    "read-only": 'sandbox_mode = "read-only"',
    "workspace-write": 'sandbox_mode = "workspace-write"',
}


_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:(?:\s*(.*))?$")
_BLOCK_MARKERS = frozenset({"|", "|-", "|+", ">", ">-", ">+"})


def _skill_dirs() -> tuple[Path, ...]:
    """Return every shipped repo skill directory.

    Rules:   A directory counts only with a `SKILL.md`; the contract skill must be present, because an empty result ships nothing and would degrade to a silent no-op. `SKILL_DIRS` caches the default tuple at import while tests may call `_skill_dirs()` against patched paths.
    """
    found = (
        tuple(path for path in sorted(SKILLS_DIR.iterdir()) if (path / "SKILL.md").is_file())
        if SKILLS_DIR.is_dir()
        else ()
    )
    return found if SKILL_DIR in found else ()


def _unquote_yaml_scalar(raw: str, source: str) -> str:
    """Validate and unquote one single-line YAML frontmatter scalar.

    Rules:   Matched double or single quotes unwrap cleanly; unquoted plain scalars must not contain `: ` or a trailing `:`, which YAML parsers reject as nested mappings.
    """
    if not raw:
        return ""
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in {'"', "'"}:
        if raw[0] == '"':
            try:
                val = json.loads(raw)
            except json.JSONDecodeError as error:
                raise ValueError(f"{source} has invalid quoted string {raw!r}") from error
            return val if isinstance(val, str) else str(val)
        return raw[1:-1].replace("''", "'")
    if raw[0] in {'"', "'"}:
        raise ValueError(f"{source} has unmatched quote in {raw!r}")
    if ": " in raw or raw.endswith(":"):
        raise ValueError(f"{source} has unquoted colon in {raw!r}; quote the YAML value")
    return raw


def _parse_nested_map(
    lines: list[str], idx: int, key: str, source: str, fields: dict[str, str]
) -> int:
    """Parse one 1-level indented YAML mapping block into dotted fields keys.

    Rules:   Every indented entry must use consistent space indentation and match `subkey: value`, validated through `_unquote_yaml_scalar`. Reject tabs, deeper nesting, or non-mapping lines with `ValueError`, and stop without swallowing trailing blanks before a non-indented line.
    """
    base_indent = len(lines[idx]) - len(lines[idx].lstrip(" "))
    while idx < len(lines):
        line = lines[idx]
        if not line.strip():
            nxt = idx + 1
            while nxt < len(lines) and not lines[nxt].strip():
                nxt += 1
            if nxt < len(lines) and lines[nxt].startswith(" "):
                idx = nxt
                continue
            break
        if not line.startswith(" "):
            break
        indent = len(line) - len(line.lstrip(" "))
        if indent != base_indent:
            raise ValueError(f"{source} frontmatter has invalid indentation at line {idx + 1}")
        match = _KEY_RE.match(line[indent:])
        if not match:
            raise ValueError(f"{source} frontmatter has invalid nested entry at line {idx + 1}")
        subkey, subraw = match.group(1), (match.group(2) or "").strip()
        fields[f"{key}.{subkey}"] = _unquote_yaml_scalar(subraw, source)
        idx += 1
    return idx


def _parse_frontmatter(path: Path) -> tuple[dict[str, str], str]:
    """Parse strict YAML frontmatter (`--- ... ---`) and return `(fields, body)`.

    Rules:   Require an opening and closing `---` fence. Every line before the closing fence must be a top-level `key: value` entry, a 1-level indented mapping under an empty `key:`, or an indented continuation of a `|`/`>` block scalar — never Markdown headings or prose above a body horizontal rule.
    """
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{path.name} has no frontmatter block")
    fields: dict[str, str] = {}
    idx = 1
    while idx < len(lines):
        line = lines[idx]
        if line.strip() == "---" and not line[:1].isspace():
            return fields, "\n".join(lines[idx + 1 :]).strip() + "\n"
        match = _KEY_RE.match(line)
        if not match:
            raise ValueError(f"{path.name} frontmatter is not closed or invalid at line {idx + 1}")
        key, raw = match.group(1), (match.group(2) or "").strip()
        idx += 1
        if raw in _BLOCK_MARKERS:
            parts: list[str] = []
            while idx < len(lines) and (not lines[idx].strip() or lines[idx][:1].isspace()):
                if lines[idx].strip():
                    parts.append(lines[idx].strip())
                idx += 1
            fields[key] = " ".join(parts)
        elif raw == "":
            probe = idx
            while probe < len(lines) and not lines[probe].strip():
                probe += 1
            if probe < len(lines) and lines[probe].startswith(" "):
                idx = _parse_nested_map(lines, probe, key, path.name, fields)
            else:
                fields[key] = ""
        else:
            fields[key] = _unquote_yaml_scalar(raw, path.name)
    raise ValueError(f"{path.name} frontmatter is not closed")


def validate_skill(path: Path) -> None:
    """Validate that a shipped SKILL.md has closed YAML frontmatter, matching name, and description.

    Rules:   Every harness discovers skills by parsing `SKILL.md` YAML frontmatter; an unclosed fence or invalid YAML scalar silently hides the skill from discovery. Require valid frontmatter, `name` matching the parent directory name, and a non-empty `description`.
    """
    fields, _ = _parse_frontmatter(path)
    name = fields.get("name", "")
    if not name:
        raise ValueError(f"{path} frontmatter has no name")
    if name != path.parent.name:
        raise ValueError(f"{path} name {name!r} does not match directory {path.parent.name!r}")
    if not fields.get("description", ""):
        raise ValueError(f"{path} frontmatter has no description")


SKILL_DIRS = _skill_dirs()


@dataclass(frozen=True)
class HarnessSpec:
    """One harness's installation surface.

    Rules:   `memory` names the files the harness reads as global instructions; each resolves to AGENTS.md. `global_base` overrides the directory those files land in (Jcode uses the home directory). `companions` is `beside` when the harness reads sibling files, or `rules` when it scans a directory of standalone rule documents. `project_alias` adds a project-root filename for a harness that does not read AGENTS.md. `project_rules_dir` writes the companions as standalone files under that directory. `global_files` and `project_files` map extra config files to a file under `contract/`. `skill_dir` is unset for harnesses that discover central `.agents/skills` (`central_skills=True`) or read no skills. `agent_dir` is the subagent directory, unset when the harness has none, and `agent_format` names the file shape that directory loads. `copy_global` writes real files because fx refuses symlinked instructions; `copy_skill` recursively copies the skill because fx refuses linked skill directories. `global_install` is false for project-only harnesses whose global memory is UI-managed.
    """

    name: str
    binaries: tuple[str, ...]
    config_dir: str
    memory: tuple[str, ...]
    skill_dir: str | None = "skills"
    central_skills: bool = False
    companions: str = "beside"
    project_alias: str | None = None
    project_rules_dir: str | None = None
    global_base: str | None = None
    global_files: tuple[tuple[str, str], ...] = ()
    project_files: tuple[tuple[str, str], ...] = ()
    copy_global: bool = False
    copy_skill: bool = False
    global_install: bool = True
    agent_dir: str | None = None
    agent_format: str = "plain"
    tier: str = "native"


SPECS = (
    HarnessSpec("claude", ("claude",), ".claude", ("AGENTS.md", "CLAUDE.md"), project_alias="CLAUDE.md", agent_dir="agents", agent_format="claude"),
    HarnessSpec("codex", ("codex",), ".codex", ("AGENTS.md",), agent_dir="agents", agent_format="codex"),
    HarnessSpec("commandcode", ("commandcode", "command-code"), ".commandcode", ("AGENTS.md",), agent_dir="agents", agent_format="commandcode"),
    HarnessSpec("grok", ("grok",), ".grok", ("AGENTS.md",), companions="rules", project_rules_dir=".grok/rules", agent_dir="agents", agent_format="grok"),
    HarnessSpec("opencode", ("opencode",), ".config/opencode", ("AGENTS.md",), skill_dir=None, central_skills=True, agent_dir="agents", agent_format="opencode"),
    HarnessSpec("factory", ("droid",), ".factory", ("AGENTS.md",), agent_dir="droids", agent_format="factory"),
    HarnessSpec("kilo", ("kilo", "kilocode"), ".config/kilo", ("AGENTS.md",), skill_dir=None, central_skills=True, agent_dir="agents", agent_format="opencode"),
    HarnessSpec("pi", ("pi",), ".pi/agent", ("AGENTS.md",)),
    HarnessSpec("cline", ("cline",), ".agents", ("AGENTS.md",)),
    HarnessSpec("agents", (), ".agents", ("AGENTS.md",), tier="agents"),
    HarnessSpec("gemini", ("gemini",), ".gemini", ("GEMINI.md",), skill_dir=None, central_skills=True, project_alias="GEMINI.md", agent_dir="agents", agent_format="gemini", tier="agents"),
    HarnessSpec("agy", ("agy",), ".gemini/config", ("AGENTS.md", "GEMINI.md"), tier="agents"),
    HarnessSpec("crush", ("crush",), ".config/crush", ("CRUSH.md",), skill_dir=None, project_alias="CRUSH.md", tier="agents"),
    HarnessSpec("cursor", ("cursor",), ".cursor", (), skill_dir=None, global_install=False, tier="agents"),
    HarnessSpec("continue", ("cn",), ".continue", (), skill_dir=None, global_install=False, project_files=((".continue/rules/agents-contract.md", "continue.md"),), tier="alias"),
    HarnessSpec("aider", ("aider",), ".aider", (), skill_dir=None, project_alias="CONVENTIONS.md", global_files=((".aider.conf.yml", "aider.conf.yml"),), project_files=((".aider.conf.yml", "aider.conf.yml"),), tier="alias"),
    HarnessSpec("qwen", ("qwen", "qwen-code"), ".qwen", ("QWEN.md",), skill_dir=None, project_alias="QWEN.md", tier="alias"),
    HarnessSpec("fx", ("fx",), ".fx", ("AGENTS.md",), copy_global=True, copy_skill=True, tier="agents"),
    HarnessSpec("hermes", ("hermes",), ".hermes", (), skill_dir="skills", tier="agents"),
    HarnessSpec("claw", ("openclaw", "claw"), ".openclaw", ("AGENTS.md",), skill_dir=None, central_skills=True, global_base=".openclaw/workspace", tier="agents"),
    HarnessSpec("jcode", ("jcode",), ".jcode", ("AGENTS.md",), skill_dir="skills", global_base="", tier="agents"),
    HarnessSpec("omp", ("omp",), ".omp/agent", ("AGENTS.md",), skill_dir=None, central_skills=True, tier="agents"),
    HarnessSpec("forge", ("forge",), "forge", ("AGENTS.md",), skill_dir="skills", tier="agents"),
    HarnessSpec("smelt", ("smelt",), ".config/smelt", ("AGENTS.md",), skill_dir="skills", tier="agents"),
    HarnessSpec("codewhale", ("codewhale", "codew"), ".codewhale", (), skill_dir="skills", tier="agents"),
    HarnessSpec("copilot", ("copilot",), ".copilot", (), skill_dir=None, central_skills=True, global_files=((".copilot/copilot-instructions.md", "AGENTS.md"),), tier="agents"),
)

HARNESSES = tuple(spec.name for spec in SPECS)
HOME_DIR = {spec.name: spec.config_dir for spec in SPECS}
SPEC_BY_NAME = {spec.name: spec for spec in SPECS}
_AGENT_DIRS = frozenset(spec.agent_dir for spec in SPECS if spec.agent_dir)


@dataclass(frozen=True)
class HarnessPlan:
    """One harness's install shape and the paths it needs.

    Rules:   `links` maps a path to create to the contract or skill source. `rules_dir` names a directory whose companion files are written whole because that harness scans it. `files` holds rendered text with no single source file, such as a subagent definition whose shape differs per harness. `copy` writes contents instead of a symlink, required for project scope where a link into the installer's checkout is dead on another clone. `boundary` confines directory traversal in project scope so symlinked subdirectories never escape `--root`.
    """

    harness: str
    links: dict[Path, Path]
    rules_dir: Path | None
    copy: bool = False
    dirs: dict[Path, Path] = field(default_factory=dict)
    files: dict[Path, str] = field(default_factory=dict)
    boundary: Path | None = None


def detect(spec: HarnessSpec, home: Path) -> bool:
    """Return whether a harness looks installed under one home.

    Rules:   A binary on PATH or an existing config directory counts. Detection never proves the harness loaded the contract; it only decides which adapters `--harness auto` selects.
    """
    return any(shutil.which(binary) for binary in spec.binaries) or (home / spec.config_dir).is_dir()


def render_agent(path: Path, agent_format: str = "plain") -> str:
    """Render one canonical agent file into a harness subagent definition.

    Rules:   The canonical file is markdown with a strict YAML `---` block holding `name`, `description`, and optional `access` (`read-only` default, or `workspace-write`), and its body is kept verbatim so every rendered shape carries identical instruction text. Refuse malformed frontmatter, a missing name, an unknown access profile, or a body that cannot sit inside a TOML multi-line literal. Never forward `access` into harness frontmatter; translate it into each harness's tool list, permission block, or Codex `sandbox_mode`. Quote YAML `description` when colons or leading quotes would break YAML parsing.
    """
    fields, body = _parse_frontmatter(path)
    name = fields.get("name")
    if not name:
        raise ValueError(f"{path.name} frontmatter has no name")
    access = fields.get("access", "read-only")
    if access not in _AGENT_TOOLS:
        raise ValueError(f"{path.name} has unknown access profile {access!r}")
    description = fields.get("description", "")
    if agent_format == "codex":
        if "'''" in body or body.rstrip("\n").endswith("'"):
            raise ValueError(f"{path.name} body cannot be embedded in a TOML string")
        return (
            f"name = {json.dumps(name)}\n"
            f"description = {json.dumps(description)}\n"
            f"{_CODEX_SANDBOX[access]}\n"
            "developer_instructions = '''\n"
            f"{body}"
            "'''\n"
        )
    yaml_desc = (
        json.dumps(description)
        if (": " in description or description.endswith(":") or description[:1] in {'"', "'"})
        else description
    )
    header = ["---", f"name: {name}", f"description: {yaml_desc}"]
    tools = _AGENT_TOOLS[access]
    header.extend(tools.get(agent_format, tools["plain"]))
    return "\n".join([*header, "---"]) + "\n\n" + body


def render_agents(spec: HarnessSpec, agents_dir: Path | None = None) -> dict[Path, str]:
    """Return every rendered agent file a harness's subagent directory needs.

    Rules:   A harness with no `agent_dir` gets nothing, because it reads no agent files and would only collect dead copies. The filename is the canonical stem plus `_AGENT_SUFFIX` for a harness that needs another extension, so two agents never collide and a re-run overwrites the same paths. Read the source directory per call so a new agent file ships without an installer edit.
    """
    if spec.agent_dir is None or agents_dir is None or not agents_dir.is_dir():
        return {}
    suffix = _AGENT_SUFFIX.get(spec.agent_format, ".md")
    return {
        path.with_suffix(suffix).name: render_agent(path, spec.agent_format)
        for path in sorted(agents_dir.glob("*.md"))
    }


def render_grok_rules(contract_dir: Path) -> dict[str, str]:
    """Return the companion files a rules-directory harness needs as standalone documents.

    Rules:   These harnesses read every `*.md` directly inside the rules directory, so each companion ships whole. Keep the filename stem: a stable alphabetical order keeps the prompt cache warm.
    """
    return {
        name: (contract_dir / name).read_text(encoding="utf-8")
        for name in COMPANIONS
    }


def _sync_copy(source: Path, target: Path, dry_run: bool = False) -> str:
    """Copy source over target through the shared file writer.

    Rules:   Byte comparison and staged replacement live in `_copy`; a mirror re-run must report `unchanged` and a dry run must write nothing. The target is always a regular file, not a linked skill tree.
    """
    return _copy(target, source, dry_run)


def sync_contract_mirror(
    contract_dir: Path, skill_dir: Path, dry_run: bool = False
) -> list[tuple[Path, str]]:
    """Write the skill's copies of the contract and all seven companions.

    Rules:   The skill reads `references/contract.md`, `references/codedna.md`, `references/commands.md`, and the five remaining companions (`semble.md`, `caveman.md`, `ponytail.md`, `loop.md`, `review.md`); each copy must match its source byte for byte — a stale mirror makes the skill and contract disagree. Compare before writing so a re-run reports `unchanged`; return every path with its action and write nothing when `dry_run`.
    """
    references = skill_dir / "references"
    pairs = (
        ("AGENTS.md", "contract.md"),
        ("codedna.md", "codedna.md"),
        ("RTK.md", "commands.md"),
        ("semble.md", "semble.md"),
        ("caveman.md", "caveman.md"),
        ("ponytail.md", "ponytail.md"),
        ("loop.md", "loop.md"),
        ("review.md", "review.md"),
    )
    return [
        (references / dest, _sync_copy(contract_dir / src, references / dest, dry_run))
        for src, dest in pairs
    ]


def sync_agent_references(
    agents_dir: Path, team_skill_dir: Path, dry_run: bool = False
) -> list[tuple[Path, str]]:
    """Mirror canonical subagent definitions into `agent-teams-contract/references/`.

    Rules:   Harnesses without an agent directory (such as `agy`, Pi, Cline, and `fx`) still load skills under `.agents/skills/`. Mirroring `contract/agents/*.md` into `agent-teams-contract/references/` gives runtime subagents and Model Panels byte-identical role bodies on disk without consuming any rule-file token budget. Compare before writing so re-runs report `unchanged` and honor `dry_run`.
    """
    if not agents_dir.is_dir() or not team_skill_dir.is_dir():
        return []
    references = team_skill_dir / "references"
    return [
        (references / source.name, _sync_copy(source, references / source.name, dry_run))
        for source in sorted(agents_dir.glob("*.md"))
    ]


def sync_skill_companions(
    contract_dir: Path, agents_dir: Path, skills_dir: Path, dry_run: bool = False
) -> list[tuple[Path, str]]:
    """Mirror companion and canonical role files needed by standalone sibling skills.

    Rules:   Sibling skills (`agent-teams-contract`, `ship-check-contract`, `session-continuity-contract`) must work standalone without the top-level contract. Keep `agent-teams-contract/references/*.md` role mirrors in `sync_agent_references` so existing callers keep working; mirror the remaining companions and `ship-check-contract` role files here via `_sync_copy`, reporting `unchanged` on equal bytes and writing nothing when `dry_run`.
    """
    pairs: list[tuple[Path, Path]] = []
    if contract_dir.is_dir():
        pairs.extend(
            (
                (contract_dir / "loop.md", skills_dir / "agent-teams-contract" / "references" / "loop.md"),
                (contract_dir / "review.md", skills_dir / "agent-teams-contract" / "references" / "review.md"),
                (contract_dir / "review.md", skills_dir / "ship-check-contract" / "references" / "review.md"),
                (
                    contract_dir / "loop.md",
                    skills_dir / "session-continuity-contract" / "references" / "loop.md",
                ),
            )
        )
    if agents_dir.is_dir():
        ship_refs = skills_dir / "ship-check-contract" / "references"
        pairs.extend((source, ship_refs / source.name) for source in sorted(agents_dir.glob("*.md")))
    return [(target, _sync_copy(source, target, dry_run)) for source, target in pairs]


def sync_plugin_agents(
    agents_dir: Path, plugin_agents_dir: Path, dry_run: bool = False
) -> list[tuple[Path, str]]:
    """Render canonical agents in Claude format into the plugin agents directory.

    Rules:   Claude plugin distribution reads `agents/*.md` rendered with Claude tool frontmatter. Render each canonical file via `render_agent(..., "claude")`; compare existing real-file bytes when `dry_run` without writing, and on real runs write through `_write_text` and verify with `_verify_target`.
    """
    if not agents_dir.is_dir():
        return []
    results: list[tuple[Path, str]] = []
    for source in sorted(agents_dir.glob("*.md")):
        target = plugin_agents_dir / source.name
        text = render_agent(source, "claude")
        if dry_run:
            same = (
                target.is_file()
                and not target.is_symlink()
                and target.read_bytes() == text.encode("utf-8")
            )
            action = (
                "unchanged"
                if same
                else ("replaced" if (target.is_symlink() or target.exists()) else "wrote")
            )
            results.append((target, action))
            continue
        action = _write_text(target, text)
        _verify_target(target, "file")
        results.append((target, action))
    return results


def _companion_links(base: Path) -> dict[Path, Path]:
    """Return the companion links that live beside one harness's AGENTS.md.

    Rules:   The contract names each companion by bare filename, so a harness reading sibling files gets every entry in `COMPANIONS`. A rules-directory harness gets none here because its whole companions are written into the rules directory instead.
    """
    return {base / name: CONTRACT_DIR / name for name in COMPANIONS}


def plan_harnesses(home: Path) -> dict[str, HarnessPlan]:
    """Return the user-scope install shape for every harness with global memory.

    Rules:   Resolve every target under the caller's home so a test can point at a temporary directory and never touch real configs. Each spec supplies its memory filenames, companion mode, and skill directory. Harnesses whose global memory is UI-managed are skipped here and handled only in project scope.
    """
    plans: dict[str, HarnessPlan] = {}
    for spec in SPECS:
        if not spec.global_install:
            continue
        if not spec.memory and not spec.global_files and not spec.skill_dir:
            continue
        base = home / spec.config_dir
        memory_base = home / spec.global_base if spec.global_base is not None else base
        links: dict[Path, Path] = {
            memory_base / name: CONTRACT_DIR / "AGENTS.md" for name in spec.memory
        }
        dirs: dict[Path, Path] = {}
        rules_dir = memory_base / "rules" if spec.companions == "rules" else None
        if rules_dir is None and spec.memory:
            links.update(_companion_links(memory_base))
        if spec.skill_dir:
            for skill in SKILL_DIRS:
                target = base / spec.skill_dir / skill.name
                if spec.copy_skill:
                    dirs[target] = skill
                else:
                    links[target] = skill
        elif spec.central_skills:
            for skill in SKILL_DIRS:
                links[home / ".agents" / "skills" / skill.name] = skill
        for target, source in spec.global_files:
            links[home / target] = CONTRACT_DIR / source
        files = {}
        if spec.agent_dir:
            base_agents = base / spec.agent_dir
            files = {
                base_agents / name: text
                for name, text in render_agents(spec, AGENTS_DIR).items()
            }
        plans[spec.name] = HarnessPlan(
            spec.name, links, rules_dir, copy=spec.copy_global, dirs=dirs, files=files
        )
    return plans


def plan_project(root: Path) -> dict[str, HarnessPlan]:
    """Return the project-scope shape, rooted at one repository.

    Rules:   A project install lands real files, not links: the contract is committed, and a symlink into the installing machine's checkout is dead on another clone. Every plan shares root AGENTS.md and the companions so named references resolve. A harness that needs its own filename gets an alias; a rules-directory harness gets its companions written there too.
    """
    agent = root / "AGENTS.md"
    plans: dict[str, HarnessPlan] = {}
    for spec in SPECS:
        links: dict[Path, Path] = {agent: CONTRACT_DIR / "AGENTS.md"}
        if spec.project_alias:
            links[root / spec.project_alias] = CONTRACT_DIR / "AGENTS.md"
        links.update(_companion_links(root))
        for target, source in spec.project_files:
            links[root / target] = CONTRACT_DIR / source
        rules_dir = root / spec.project_rules_dir if spec.project_rules_dir else None
        plans[spec.name] = HarnessPlan(spec.name, links, rules_dir, copy=True, boundary=root)
    return plans


def _link(target: Path, source: Path, dry_run: bool = False) -> str:
    """Point target at source and report what happened.

    Rules:   Replace a stale link or an existing file, because a leftover copy shadows the contract and drifts from it — that is the failure this script exists to end. Remove a real directory only when the caller chose --force, since a skill directory is not a file to unlink. Create the parent directory first; a harness directory may not exist yet. A dry run reports the same decision and changes nothing.
    """
    current = target.is_symlink() and Path(os.path.realpath(target)) == source
    if current:
        return "unchanged"
    action = "replaced" if (target.is_symlink() or target.exists()) else "linked"
    if dry_run:
        return action
    target.parent.mkdir(parents=True, exist_ok=True)
    if action == "replaced":
        if target.is_dir() and not target.is_symlink():
            shutil.rmtree(target)
        else:
            target.unlink()
    target.symlink_to(source)
    return action


def _same_tree(left: Path, right: Path) -> bool:
    """Return whether two directories contain the same relative files and bytes.

    Rules:   A copied skill is idempotent only when its file set and contents match; otherwise the next install must refresh it. Ignore directory mtimes and Python bytecode caches, which every test run changes.
    """
    if not left.is_dir() or left.is_symlink() or not right.is_dir():
        return False
    def source_files(root: Path) -> set[Path]:
        return {
            path.relative_to(root)
            for path in root.rglob("*")
            if path.is_file()
            and "__pycache__" not in path.relative_to(root).parts
            and path.suffix not in (".pyc", ".pyo")
        }
    left_files = source_files(left)
    right_files = source_files(right)
    return left_files == right_files and all(
        (left / name).read_bytes() == (right / name).read_bytes()
        for name in left_files
    )


def _agent_body(text: str) -> str:
    """Return a rendered agent's instruction body without its frontmatter.

    Rules:   An earlier release wrote the same canonical body under a different header (Grok `readonly: true`, Factory's tool list). Comparing bodies distinguishes our own previous render from a user-authored agent: an edit to the body is the user's, a header-only change is ours. Strip the markdown `---` block or the Codex `developer_instructions` literal, then compare trimmed text.
    """
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        try:
            end = lines.index("---", 1)
        except ValueError:
            return text.strip()
        return "\n".join(lines[end + 1 :]).strip()
    marker = "developer_instructions = '''"
    if marker in text:
        body = text.split(marker, 1)[1]
        if body.endswith("'''\n"):
            body = body[: -len("'''\n")]
        elif body.endswith("'''"):
            body = body[: -len("'''")]
        return body.strip()
    return text.strip()


_GENERATED_AGENT_KEYS = frozenset(
    {
        "name",
        "description",
        "tools",
        "disallowedTools",
        "mode",
        "permission",
        "edit",
        "bash",
        "read",
        "readonly",
        "sandbox_mode",
        "developer_instructions",
    }
)


def _agent_header_keys(text: str) -> set[str]:
    """Return the frontmatter keys a rendered agent file carries.

    Rules:   Read the markdown `---` block or the Codex TOML keys before `developer_instructions`, including opencode's nested permission keys, which are indented `key: value` lines. A line with neither separator is not a key. An unclosed markdown block yields the keys it could read, since the body check that follows decides ownership anyway.
    """
    lines = text.splitlines()
    keys: set[str] = set()
    if lines and lines[0].strip() == "---":
        try:
            end = lines.index("---", 1)
        except ValueError:
            end = len(lines)
        header, separator = lines[1:end], (":", "=")
    else:
        header, separator = [], ("=",)
        for line in lines:
            if line.startswith("developer_instructions"):
                break
            header.append(line)
    for line in header:
        for sep in separator:
            key, mark, _ = line.partition(sep)
            if mark and key.strip():
                keys.add(key.strip())
                break
    return keys


def _is_prior_agent_render(text: str, canonical_bodies: set[str]) -> bool:
    """Return whether an existing agent file is this installer's own earlier render.

    Rules:   Require both conditions, because either alone is unsafe. The body must still match a canonical body, so a user who edited the instructions keeps their file. The header must carry no key this installer does not generate, so a user who added `model:`, `reasoningEffort:`, `maxTurns:`, `mcpServers:`, `kind:`, `temperature:` or `max_turns:` keeps their customization. A header-only change is a release upgrading its own file, which is why a stale Grok `tools: shell_command` allowlist must not demand `--force`.
    """
    if _agent_header_keys(text) - _GENERATED_AGENT_KEYS:
        return False
    return _agent_body(text) in canonical_bodies


def _symlink_parent(target: Path, boundary: Path | None) -> Path | None:
    """Return the first symlinked parent directory between boundary and target, if any.

    Rules:   Walk relative components strictly inside `boundary` so OS-level symlinks above `--root` (such as `/tmp -> /private/tmp`) are ignored while symlinked subdirectories inside an untrusted repository (`.grok -> /victim`) are caught.
    """
    if boundary is None:
        return None
    try:
        parts = target.parent.relative_to(boundary).parts
    except ValueError:
        return None
    current = boundary
    for part in parts:
        current = current / part
        if current.is_symlink():
            return current
    return None


def _guard_parent(target: Path, boundary: Path | None) -> None:
    """Raise when writing target would traverse a symlinked parent inside boundary.

    Rules:   Even `--force` must never follow a symlinked directory inside `--root` to write or delete files outside the project root.
    """
    sym = _symlink_parent(target, boundary)
    if sym is not None:
        raise OSError(f"refusing to traverse symlinked directory {sym} inside {boundary}")


def _note_file_conflict(
    target: Path, expected: bytes, owned_link: bool, boundary: Path | None, conflicts: list[Path]
) -> None:
    """Append target or its symlinked parent to conflicts when writing would clobber user state.

    Rules:   Check symlinked parents inside `boundary` first so pre-planted directory symlinks under `--root` are refused. Symlinks at `target` are allowed only when `owned_link` is true; differing regular files and non-file nodes are conflicts.
    """
    sym = _symlink_parent(target, boundary)
    if sym is not None:
        if sym not in conflicts:
            conflicts.append(sym)
        return
    if target in conflicts:
        return
    if target.is_symlink():
        if not owned_link:
            conflicts.append(target)
        return
    if target.is_file():
        if target.read_bytes() != expected:
            conflicts.append(target)
    elif target.exists():
        conflicts.append(target)


def _collect_plan_conflicts(
    plan: HarnessPlan, contract_dir: Path, canonical_bodies: set[str], conflicts: list[Path]
) -> None:
    """Record every conflicting path in one HarnessPlan.

    Rules:   Preserve prior-release agent renders whose body matches a canonical agent and whose header carries only generated keys; refuse user-edited bodies, extra header keys, differing files, foreign symlinks, and symlinked project subdirectories.
    """
    owned_link = not plan.copy
    for target, source in plan.links.items():
        if source.is_dir():
            sym = _symlink_parent(target, plan.boundary)
            if sym is not None and sym not in conflicts:
                conflicts.append(sym)
            elif target not in conflicts and (target.exists() or target.is_symlink()):
                if not (target.is_symlink() and owned_link):
                    conflicts.append(target)
        else:
            _note_file_conflict(target, source.read_bytes(), owned_link, plan.boundary, conflicts)
    for target, source in plan.dirs.items():
        sym = _symlink_parent(target, plan.boundary)
        if sym is not None and sym not in conflicts:
            conflicts.append(sym)
        elif (target.exists() or target.is_symlink()) and not (target.is_symlink() and owned_link):
            if not _same_tree(target, source) and target not in conflicts:
                conflicts.append(target)
    for target, text in plan.files.items():
        if _symlink_parent(target, plan.boundary) is None and target.is_file() and not target.is_symlink():
            try:
                existing = target.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                existing = None
            if existing is not None and (existing == text or _is_prior_agent_render(existing, canonical_bodies)):
                continue
        _note_file_conflict(target, text.encode(), False, plan.boundary, conflicts)
    if plan.rules_dir is not None:
        for name, text in render_grok_rules(contract_dir).items():
            _note_file_conflict(plan.rules_dir / name, text.encode(), False, plan.boundary, conflicts)


def _canonical_agent_bodies(contract_dir: Path) -> set[str]:
    """Return the instruction body of every canonical subagent file.

    Rules:   Install conflict checks and uninstall both need the bodies to recognize an earlier release's agent render after a header-only change.
    """
    return {
        _agent_body(path.read_text(encoding="utf-8"))
        for path in (contract_dir / "agents").glob("*.md")
    }


def find_conflicts(
    plans: dict[str, HarnessPlan], chosen: tuple[str, ...], contract_dir: Path
) -> list[Path]:
    """Return existing files an install would overwrite with different content.

    Rules:   Ownership follows the writer, not the path: link-mode plans own their symlinks, while copy-mode plans, rendered agents, and standalone rules require real files inside safe directories.
    """
    conflicts: list[Path] = []
    canonical_bodies = _canonical_agent_bodies(contract_dir)
    for harness, plan in plans.items():
        if harness in chosen:
            _collect_plan_conflicts(plan, contract_dir, canonical_bodies, conflicts)
    return conflicts


def _atomic_write_bytes(target: Path, payload: bytes, boundary: Path | None = None) -> None:
    """Write payload to target via an O_EXCL temporary sibling and atomic replace.

    Rules:   Never open a predictable `<target>.staged` path, because an attacker-planted symlink there would clobber its target outside `--root`. `tempfile.mkstemp` uses `O_CREAT | O_EXCL`, refusing symlinks; apply default `0666 & ~umask` mode before replacing `target`.
    """
    _guard_parent(target, boundary)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, raw_tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".staged")
    staged = Path(raw_tmp)
    try:
        umask = os.umask(0o077)
        os.umask(umask)
        os.fchmod(fd, 0o666 & ~umask)
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
        if target.is_symlink():
            target.unlink()
        elif target.exists() and not target.is_file():
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()
        os.replace(staged, target)
    except BaseException:
        staged.unlink(missing_ok=True)
        raise


def _copy(
    target: Path, source: Path, dry_run: bool = False, boundary: Path | None = None
) -> str:
    """Write source's contents to target and report what happened.

    Rules:   Compare bytes on real files so a re-run reports `unchanged` without churn. Check symlinked parents before any comparison or write, and stage via `_atomic_write_bytes` so partial or redirected writes cannot happen.
    """
    _guard_parent(target, boundary)
    same = target.is_file() and not target.is_symlink() and target.read_bytes() == source.read_bytes()
    if same:
        return "unchanged"
    action = "replaced" if (target.is_symlink() or target.exists()) else "wrote"
    if dry_run:
        return action
    _atomic_write_bytes(target, source.read_bytes(), boundary)
    return action


def _verify_target(target: Path, expected: str) -> None:
    """Raise when a written install path is missing or the wrong shape.

    Rules:   `file` and `dir` reject symlinks because copied and rendered targets must be real regular files or real directories; `link` requires the symlink target to exist.
    """
    if expected == "dir":
        ok = target.is_dir() and not target.is_symlink()
    elif expected == "link":
        ok = target.exists()
    else:
        ok = target.is_file() and not target.is_symlink()
    if not ok:
        raise OSError(f"{target} is not a {expected} after writing")


def _apply_links(plan: HarnessPlan, dry_run: bool) -> list[str]:
    """Write or report one plan's file and skill links.

    Rules:   A dry run reports the decision without checking resolution; a real write verifies regular files in copy mode and live targets in link mode.
    """
    actions: list[str] = []
    for target, source in plan.links.items():
        if plan.copy:
            action = _copy(target, source, dry_run, plan.boundary)
        else:
            _guard_parent(target, plan.boundary)
            action = _link(target, source, dry_run)
        if not dry_run:
            expected = "file" if (plan.copy and not source.is_dir()) else "link"
            _verify_target(target, expected)
        actions.append(f"{plan.harness}: {action} {target}")
    return actions


def _apply_dirs(plan: HarnessPlan, dry_run: bool) -> list[str]:
    """Copy or report one plan's directory trees, such as a real skill copy.

    Rules:   Compare the whole tree first so a re-run stays `unchanged`; stage into an exclusive `mkdtemp` sibling before replacing `target` so pre-planted symlinks or failed copies never clobber existing state.
    """
    actions: list[str] = []
    for target, source in plan.dirs.items():
        _guard_parent(target, plan.boundary)
        same = _same_tree(target, source)
        if dry_run:
            action = "unchanged" if same else ("replaced" if target.is_symlink() or target.exists() else "wrote")
            actions.append(f"{plan.harness}: {action} {target}")
            continue
        if same:
            actions.append(f"{plan.harness}: unchanged {target}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        staged_parent = Path(tempfile.mkdtemp(dir=target.parent, prefix=f".{target.name}.", suffix=".staged"))
        staged = staged_parent / "tree"
        try:
            shutil.copytree(source, staged, ignore=_COPY_IGNORE)
            umask = os.umask(0o077)
            os.umask(umask)
            os.chmod(staged, 0o777 & ~umask)
            if target.is_symlink() or target.is_file():
                target.unlink()
            elif target.exists():
                shutil.rmtree(target)
            os.replace(staged, target)
        finally:
            shutil.rmtree(staged_parent, ignore_errors=True)
        _verify_target(target, "dir")
        actions.append(f"{plan.harness}: wrote {target}")
    return actions


def _write_text(target: Path, text: str, boundary: Path | None = None) -> str:
    """Write text through an exclusive staged sibling and report the action.

    Rules:   Stage via `_atomic_write_bytes` before removing a directory or symlink at `target`, and return `unchanged` when real-file bytes already match.
    """
    _guard_parent(target, boundary)
    payload = text.encode("utf-8")
    same = target.is_file() and not target.is_symlink() and target.read_bytes() == payload
    if same:
        return "unchanged"
    action = "replaced" if target.is_symlink() or target.exists() else "wrote"
    _atomic_write_bytes(target, payload, boundary)
    return action


def _apply_rules(plan: HarnessPlan, contract_dir: Path, dry_run: bool) -> list[str]:
    """Write or report the standalone companion files a rules-directory harness scans.

    Rules:   Each companion ships whole as a regular file; a dry run rejects symlinks as `unchanged` so `--dry-run --force` agrees with a real run.
    """
    if plan.rules_dir is None:
        return []
    actions: list[str] = []
    for name, text in render_grok_rules(contract_dir).items():
        target = plan.rules_dir / name
        _guard_parent(target, plan.boundary)
        same = target.is_file() and not target.is_symlink() and target.read_bytes() == text.encode("utf-8")
        if dry_run:
            action = "unchanged" if same else "write"
            actions.append(f"{plan.harness}: {action} {target} (dry run)")
            continue
        action = _write_text(target, text, plan.boundary)
        _verify_target(target, "file")
        actions.append(f"{plan.harness}: {action} {target}")
    return actions


def _apply_files(plan: HarnessPlan, dry_run: bool) -> list[str]:
    """Write or report one plan's rendered files, such as subagent definitions.

    Rules:   These have no source file to link, so each is written whole through `_write_text` and verified as a regular file. A dry run reports `write` or `unchanged` and touches nothing.
    """
    actions: list[str] = []
    for target, text in plan.files.items():
        _guard_parent(target, plan.boundary)
        same = target.is_file() and not target.is_symlink() and target.read_bytes() == text.encode("utf-8")
        if dry_run:
            actions.append(f"{plan.harness}: {'unchanged' if same else 'write'} {target} (dry run)")
            continue
        action = _write_text(target, text, plan.boundary)
        _verify_target(target, "file")
        actions.append(f"{plan.harness}: {action} {target}")
    return actions


def apply_plan(plan: HarnessPlan, contract_dir: Path, dry_run: bool) -> list[str]:
    """Create one harness's links or copies and rules files, reporting each change.

    Rules:   Verify each written path resolves before reporting it, since a link to a missing source loads nothing. Report every action so a partial run shows exactly what landed. A copy plan writes file contents; a link plan points at the contract; rendered files are always written.
    """
    actions = _apply_links(plan, dry_run)
    actions.extend(_apply_dirs(plan, dry_run))
    actions.extend(_apply_files(plan, dry_run))
    actions.extend(_apply_rules(plan, contract_dir, dry_run))
    return actions


def _owned_file(target: Path, payload: bytes) -> bool:
    """Return whether target is a regular file whose bytes the installer wrote.

    Rules:   Project scope and fx copy real files, so byte identity proves ownership; a symlink, a directory, or differing bytes belongs to the user.
    """
    return target.is_file() and not target.is_symlink() and target.read_bytes() == payload


def _owned_link(target: Path, source: Path) -> bool:
    """Return whether target is a symlink that resolves exactly to source.

    Rules:   User scope links the contract and skills, so only a symlink resolving to the expected source is ours; a regular file or a foreign link belongs to the user.
    """
    return target.is_symlink() and Path(os.path.realpath(target)) == source


def _owned_render(target: Path, text: str, canonical_bodies: set[str]) -> bool:
    """Return whether a rendered agent file is the installer's current or prior output.

    Rules:   Byte equality covers the current release; `_is_prior_agent_render` covers a header-only upgrade whose body still matches a canonical agent. An edited body or an added frontmatter key belongs to the user.
    """
    if _owned_file(target, text.encode("utf-8")):
        return True
    if not target.is_file() or target.is_symlink():
        return False
    try:
        existing = target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return False
    return _is_prior_agent_render(existing, canonical_bodies)


def _remove_target(target: Path) -> str:
    """Remove one owned file, symlink, or copied skill tree.

    Rules:   Unlink a file or symlink and remove a real directory tree with `rmtree`, because fx installs the skill as a copy.
    """
    if target.is_dir() and not target.is_symlink():
        shutil.rmtree(target)
    else:
        target.unlink()
    return "removed"


def _uninstall_action(plan: HarnessPlan, target: Path, owned: bool, dry_run: bool) -> str:
    """Report or perform one uninstall decision.

    Rules:   A path no longer present is `missing`; a path the plan cannot prove it wrote is `kept` and untouched; an owned path is reported as `remove (dry run)` without writing, or removed for real.
    """
    if not (target.exists() or target.is_symlink()):
        return f"{plan.harness}: missing {target}"
    if not owned:
        return f"{plan.harness}: kept {target} (not owned)"
    if dry_run:
        return f"{plan.harness}: remove {target} (dry run)"
    return f"{plan.harness}: {_remove_target(target)} {target}"


def _plan_uninstall_decisions(
    plan: HarnessPlan, contract_dir: Path, canonical_bodies: set[str]
) -> list[tuple[Path, bool]]:
    """Return every planned target with whether the installer owns it.

    Rules:   Decide the whole plan before removing anything, because deleting a shared symlink changes how a later target resolves; a legacy link through `~/.agents/skills/*` would otherwise look unowned once that shared link is gone.
    """
    decisions: list[tuple[Path, bool]] = []
    for target, source in plan.links.items():
        _guard_parent(target, plan.boundary)
        owned = _owned_file(target, source.read_bytes()) if plan.copy else _owned_link(target, source)
        decisions.append((target, owned))
    for target, source in plan.dirs.items():
        _guard_parent(target, plan.boundary)
        decisions.append((target, _same_tree(target, source)))
    for target, text in plan.files.items():
        _guard_parent(target, plan.boundary)
        decisions.append((target, _owned_render(target, text, canonical_bodies)))
    if plan.rules_dir is not None:
        for name, text in render_grok_rules(contract_dir).items():
            target = plan.rules_dir / name
            _guard_parent(target, plan.boundary)
            decisions.append((target, _owned_file(target, text.encode("utf-8"))))
    return decisions


def uninstall_plan(
    plan: HarnessPlan,
    contract_dir: Path,
    canonical_bodies: set[str],
    dry_run: bool = False,
) -> list[str]:
    """Remove exactly the paths one harness plan installed and nothing else.

    Rules:   Ownership follows the writer: copy mode removes a regular file whose bytes match its source, link mode removes only a symlink resolving to its source, and a copied tree goes only when `_same_tree` matches. Rendered agents also remove a prior release render whose body is unchanged. Decide every target before removing any, so one owned link cannot change another's ownership; missing and user-owned paths are reported and left alone, and a dry run writes nothing.
    """
    decisions = _plan_uninstall_decisions(plan, contract_dir, canonical_bodies)
    return [
        _uninstall_action(plan, target, owned, dry_run)
        for target, owned in decisions
    ]


def print_harnesses(home: Path, show_status: bool = True) -> None:
    """Print the adapter registry, optionally with detection status.

    Rules:   Report the tier and every candidate binary so a missing install is actionable. `--list-harnesses` omits detection so it stays a pure registry; `--detect` adds it. Detection is advisory, not proof that the harness loads the contract.
    """
    for spec in SPECS:
        base = f"{spec.name:12} {spec.tier:7} "
        if show_status:
            base += f"{'detected' if detect(spec, home) else 'missing':8} "
        print(f"{base}config={spec.config_dir} binaries={','.join(spec.binaries) or '-'}")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    """Parse the installer command line.

    Rules:   Defaults stay safe: user scope, all harnesses, no writes when `--dry-run`. Every harness name is a valid choice so a typo fails in argparse rather than silently installing nothing.
    """
    parser = argparse.ArgumentParser(
        description="Install the lowheat contract into each harness."
    )
    parser.add_argument("--home", default=str(Path.home()), help="home to wire")
    parser.add_argument(
        "--harness",
        choices=(*HARNESSES, "all", "auto"),
        default="all",
        help="which to wire; auto selects detected harnesses",
    )
    parser.add_argument(
        "--scope",
        choices=("user", "project"),
        default="user",
        help="user scope wires harness config dirs; project scope writes the repo root",
    )
    parser.add_argument("--root", default=".", help="project root for --scope project")
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="remove the selected paths this installer owns instead of installing",
    )
    parser.add_argument("--dry-run", action="store_true", help="report, do not write")
    parser.add_argument(
        "--check",
        action="store_true",
        help="read-only: exit 1 when a selected path is stale",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing contract file or directory",
    )
    parser.add_argument(
        "--list-harnesses",
        action="store_true",
        help="print supported harnesses and exit",
    )
    parser.add_argument(
        "--detect",
        action="store_true",
        help="print harness detection status and exit",
    )
    return parser.parse_args(argv)


def _require_directory(path: Path, label: str) -> str | None:
    """Return a clean error when a CLI path is missing or not a directory.

    Rules:   Validate before any mirror or target write; a file at the path would otherwise raise from `mkdir` or `os.replace` after partial work.
    """
    if not path.exists():
        return f"install: {label} {path} does not exist"
    if not path.is_dir():
        return f"install: {label} {path} is not a directory"
    return None


def _resolve_scope(args: argparse.Namespace, home: Path) -> tuple[Path | None, str | None]:
    """Return the resolved project root, or validate the user-scope home.

    Rules:   Project scope accepts an existing repository outside the lowheat checkout; nesting inside it would overwrite `contract/` sources. User scope needs an existing home but never touches the project root.
    """
    if args.scope == "project":
        root = Path(args.root).expanduser().resolve()
        error = _require_directory(root, "project root")
        if error is not None:
            return None, error
        if root == _HERE or root.is_relative_to(_HERE) or _HERE.is_relative_to(root):
            return None, (
                f"install: {root} overlaps the lowheat source checkout, not a project — "
                "project scope would duplicate contract/ into that tree"
            )
        return root, None
    error = _require_directory(home, "home")
    return (None, error) if error is not None else (None, None)


def _select_harnesses(args: argparse.Namespace, home: Path) -> tuple[tuple[str, ...], str | None]:
    """Return the harnesses the request selected.

    Rules:   `all` is the full registry; `auto` selects detected harnesses, refuses an empty result, and includes the shared central `agents` fallback when at least one harness is detected; one name is passed through.
    """
    if args.harness == "all":
        return HARNESSES, None
    if args.harness == "auto":
        chosen = tuple(spec.name for spec in SPECS if detect(spec, home))
        if not chosen:
            return (), "install: no harness detected under this home"
        return chosen if "agents" in chosen else (*chosen, "agents"), None
    return (args.harness,), None


def _selected_plans(
    plans: dict[str, HarnessPlan], chosen: tuple[str, ...]
) -> dict[str, HarnessPlan]:
    """Return the plans for the selected harnesses only.

    Rules:   Project-only harnesses have no user-scope plan; dropping them here is what makes a no-op explicit instead of installing nothing silently.
    """
    return {name: plan for name, plan in plans.items() if name in chosen}


def _sync_mirrors(dry_run: bool) -> list[str]:
    """Write or report skill mirrors, sibling references, and Claude plugin agents.

    Rules:   Report `unchanged` instead of rewriting equal bytes, and honor `--dry-run` so the report matches a real run. Return every line so `--check` can decide whether any mirror or plugin agent is stale.
    """
    groups = (
        ("contract", sync_contract_mirror(CONTRACT_DIR, SKILL_DIR, dry_run)),
        ("agents", sync_agent_references(AGENTS_DIR, TEAM_SKILL_DIR, dry_run)),
        ("skills", sync_skill_companions(CONTRACT_DIR, AGENTS_DIR, SKILLS_DIR, dry_run)),
        ("plugin-agents", sync_plugin_agents(AGENTS_DIR, PLUGIN_AGENTS_DIR, dry_run)),
    )
    actions: list[str] = []
    for label, entries in groups:
        for path, action in entries:
            line = f"{label}: {action} {path}"
            print(line)
            actions.append(line)
    return actions


def _apply_selected(
    plans: dict[str, HarnessPlan], chosen: tuple[str, ...], dry_run: bool
) -> list[str]:
    """Apply each selected harness once, skipping paths an earlier harness already emitted.

    Rules:   Cline and the central `.agents` adapter share the same targets; custom adapters may overlap too. Deduplicate links, tree targets, and rendered files before writing so the second harness never repeats a write. Return every action for `--check`.
    """
    emitted: set[Path] = set()
    actions: list[str] = []
    for harness, plan in plans.items():
        if harness not in chosen:
            continue
        unique = HarnessPlan(
            plan.harness,
            {t: s for t, s in plan.links.items() if t not in emitted},
            plan.rules_dir,
            plan.copy,
            plan.dirs,
            {t: x for t, x in plan.files.items() if t not in emitted},
            plan.boundary,
        )
        emitted.update(unique.links)
        emitted.update(unique.dirs)
        emitted.update(unique.files)
        for action in apply_plan(unique, CONTRACT_DIR, dry_run):
            print(action)
            actions.append(action)
    return actions


def _uninstall_selected(
    plans: dict[str, HarnessPlan],
    chosen: tuple[str, ...],
    contract_dir: Path,
    dry_run: bool,
) -> list[str]:
    """Remove each selected harness's paths once, skipping shared targets already handled.

    Rules:   Cline and the central `.agents` adapter share targets, so deduplicate links, trees, and rendered files exactly as the installer does. Decide ownership for every remaining target before deleting anything, because removing a shared symlink changes how links through it resolve. Print every action and return it.
    """
    emitted: set[Path] = set()
    actions: list[str] = []
    canonical_bodies = _canonical_agent_bodies(contract_dir)
    decided: list[tuple[HarnessPlan, list[tuple[Path, bool]]]] = []
    for plan in plans.values():
        if plan.harness not in chosen:
            continue
        unique = HarnessPlan(
            plan.harness,
            {t: s for t, s in plan.links.items() if t not in emitted},
            plan.rules_dir,
            plan.copy,
            {t: s for t, s in plan.dirs.items() if t not in emitted},
            {t: x for t, x in plan.files.items() if t not in emitted},
            plan.boundary,
        )
        emitted.update(unique.links)
        emitted.update(unique.dirs)
        emitted.update(unique.files)
        decided.append((unique, _plan_uninstall_decisions(unique, contract_dir, canonical_bodies)))
    for plan, decisions in decided:
        for target, owned in decisions:
            action = _uninstall_action(plan, target, owned, dry_run)
            print(action)
            actions.append(action)
    return actions


def _refuse_conflicts(
    plans: dict[str, HarnessPlan], chosen: tuple[str, ...], force: bool
) -> bool:
    """Report and refuse foreign files unless the caller forced replacement.

    Rules:   Every conflicting path is printed before the run exits, and `--force` bypasses the refusal entirely. A missing conflict means the install may proceed.
    """
    conflicts = find_conflicts(plans, chosen, CONTRACT_DIR)
    if not conflicts or force:
        return False
    for path in conflicts:
        print(f"install: refusing to overwrite {path}", file=sys.stderr)
    print(
        "install: that file is not ours; re-run with --force to replace it",
        file=sys.stderr,
    )
    if any(path.parent.name in _AGENT_DIRS for path in conflicts):
        print(
            "install: an agent file is yours once you edit its instructions or add a "
            "frontmatter key; a different header over an unchanged body upgrades "
            "without --force",
            file=sys.stderr,
        )
    return True


def _is_unchanged_action(line: str) -> bool:
    """Return whether a reported action is `unchanged`, not merely a path match.

    Rules:   Match the leading verb after `harness: `, because a target path may itself contain the word `unchanged`. A dry-run rules action reports `write`, which is drift.
    """
    body = line.split(": ", 1)[-1]
    return body.split(maxsplit=1)[0] == "unchanged"


def _execute(
    args: argparse.Namespace,
    plans: dict[str, HarnessPlan],
    selected: dict[str, HarnessPlan],
) -> int:
    """Run the selected install, uninstall, or read-only drift check.

    Rules:   `--uninstall` removes only paths each plan can prove it wrote and never syncs the checkout mirrors. `--check` never writes: conflicts and any action other than `unchanged` mean drift and exit 1. A normal run keeps the existing conflict refusal, then writes mirrors and harness plans.
    """
    try:
        if args.uninstall:
            _uninstall_selected(plans, tuple(selected), CONTRACT_DIR, args.dry_run)
            return 0
        if args.check:
            conflicts = find_conflicts(plans, tuple(selected), CONTRACT_DIR)
            if conflicts:
                for path in conflicts:
                    print(f"install: stale {path}", file=sys.stderr)
                return 1
        elif _refuse_conflicts(plans, tuple(selected), args.force):
            return 1
        dry_run = args.dry_run or args.check
        actions = _sync_mirrors(dry_run)
        actions.extend(_apply_selected(plans, tuple(selected), dry_run))
    except OSError as error:
        print(f"install: {error}", file=sys.stderr)
        return 1
    if not args.check:
        return 0
    stale = [action for action in actions if not _is_unchanged_action(action)]
    if stale:
        for action in stale:
            print(f"install: stale {action}", file=sys.stderr)
        return 1
    print("install: all selected paths match")
    return 0


def _validate_sources() -> str | None:
    """Return an error when contract sources, skills, or canonical agents are missing or malformed.

    Rules:   Refuse to run when `AGENTS.md` or `SKILL_DIRS` is missing, or when any shipped `SKILL.md` or `contract/agents/*.md` fails validation — a half-installed contract or invisible unclosed manifest is worse than failing fast.
    """
    if not (CONTRACT_DIR / "AGENTS.md").is_file():
        return f"install: {CONTRACT_DIR / 'AGENTS.md'} is missing"
    if not SKILL_DIRS:
        return (
            f"install: no skill with a SKILL.md under {SKILLS_DIR}; "
            "refusing to install a contract with no bootstrap skill"
        )
    try:
        for skill in SKILL_DIRS:
            validate_skill(skill / "SKILL.md")
        if AGENTS_DIR.is_dir():
            for agent in sorted(AGENTS_DIR.glob("*.md")):
                render_agent(agent, "plain")
                render_agent(agent, "codex")
    except (OSError, ValueError) as error:
        return f"install: {error}"
    return None


def main(argv: list[str] | None = None) -> int:
    """Wire the contract into harnesses, or remove it, then sync the skill mirror.

    Rules:   Refuse to run when contract sources or skill manifests fail validation. Validate paths before writing, report project-only selections instead of silently doing nothing, and print every action; exit 0 whether or not anything changed, so a re-run is safe in a script. `--check`, `--list-harnesses`, and `--detect` are read-only, and `--check` cannot be combined with `--uninstall`.
    """
    args = _parse_args(argv)
    home = Path(args.home).expanduser()
    if args.list_harnesses or args.detect:
        print_harnesses(home, show_status=args.detect)
        return 0
    if args.check and args.uninstall:
        print("install: --check and --uninstall cannot be combined", file=sys.stderr)
        return 1

    source_error = _validate_sources()
    if source_error is not None:
        print(source_error, file=sys.stderr)
        return 1

    project_root, error = _resolve_scope(args, home)
    if error is not None:
        print(error, file=sys.stderr)
        return 1

    chosen, error = _select_harnesses(args, home)
    if error is not None:
        print(error, file=sys.stderr)
        return 1

    plans = plan_harnesses(home) if args.scope == "user" else plan_project(project_root)
    selected = _selected_plans(plans, chosen)
    skipped = [name for name in chosen if name not in plans]
    if skipped and args.harness != "all":
        print(
            f"install: {', '.join(skipped)} not available in user scope; use --scope project",
            file=sys.stderr,
        )
    if not selected:
        if args.check:
            print(
                "install: no installable surface to check; use --scope project",
                file=sys.stderr,
            )
            return 1
        return 0
    return _execute(args, plans, selected)


if __name__ == "__main__":
    raise SystemExit(main())
