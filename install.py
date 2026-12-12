#!/usr/bin/env python3
"""Install, verify, or uninstall lowheat contract, skills, and subagents for Tier-1 harnesses."""

from __future__ import annotations

import argparse
import dataclasses
import functools
import json
import os
import shutil
import stat
import sys
import tempfile
from pathlib import Path
from typing import Literal

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 fallback
    tomllib = None

REPO_ROOT = Path(__file__).resolve().parent
CONTRACT_DIR = REPO_ROOT / "contract"
AGENTS_SRC_DIR = CONTRACT_DIR / "agents"
SKILLS_SRC_DIR = REPO_ROOT / ".agents" / "skills"
COMPANIONS: tuple[str, ...] = ("loop.md", "review.md")
IGNORE_CACHE = frozenset({"__pycache__"})
IGNORE_SUFFIXES = frozenset({".pyc", ".pyo"})

SKILL_MIRRORS: dict[str, str] = {
    ".agents/skills/agents-contract/references/contract.md": "contract/AGENTS.md",
    ".agents/skills/agents-contract/references/loop.md": "contract/loop.md",
    ".agents/skills/agents-contract/references/builder.md": "contract/agents/builder.md",
    ".agents/skills/ship-check-contract/references/review.md": "contract/review.md",
    ".agents/skills/ship-check-contract/references/builder.md": "contract/agents/builder.md",
    ".agents/skills/ship-check-contract/references/reviewer.md": "contract/agents/reviewer.md",
    ".agents/skills/ship-check-contract/references/auditor.md": "contract/agents/auditor.md",
}

LEGACY_SKILLS: tuple[str, ...] = (
    "agent-teams-contract",
    "session-continuity-contract",
    "delete-comment",
    "agent-teams",
    "ship-check",
    "session-continuity",
)
LEGACY_COMPANIONS: tuple[str, ...] = ("RTK.md", "semble.md", "codedna.md", "caveman.md", "ponytail.md")
LEGACY_AGENTS: tuple[str, ...] = ("review-finder.md", "review-finder.toml")

AgentFormat = Literal["none", "claude", "commandcode", "codex", "opencode", "grok", "fx"]


@dataclasses.dataclass(frozen=True)
class HarnessSpec:
    name: str
    binaries: tuple[str, ...]
    user_dir: str
    user_memory: tuple[str, ...] = ("AGENTS.md",)
    project_memory: tuple[str, ...] = ("AGENTS.md",)
    companions_subdir: str = ""
    project_companions_subdir: str = ""
    skill_subdir: str | None = "skills"
    project_skill_dir: str | None = None
    central_skills: bool = False
    copy_mode: bool = False
    agent_subdir: str | None = None
    project_agent_dir: str | None = None
    agent_format: AgentFormat = "none"


HARNESSES: dict[str, HarnessSpec] = {
    "claude": HarnessSpec(
        name="claude",
        binaries=("claude",),
        user_dir=".claude",
        user_memory=("CLAUDE.md",),
        project_memory=("AGENTS.md", "CLAUDE.md"),
        project_skill_dir=".claude/skills",
        agent_subdir="agents",
        project_agent_dir=".claude/agents",
        agent_format="claude",
    ),
    "codex": HarnessSpec(
        name="codex",
        binaries=("codex",),
        user_dir=".codex",
        skill_subdir=None,
        central_skills=True,
        agent_subdir="agents",
        project_agent_dir=".codex/agents",
        agent_format="codex",
    ),
    "opencode": HarnessSpec(
        name="opencode",
        binaries=("opencode",),
        user_dir=".config/opencode",
        skill_subdir=None,
        central_skills=True,
        agent_subdir="agents",
        project_agent_dir=".opencode/agents",
        agent_format="opencode",
    ),
    "commandcode": HarnessSpec(
        name="commandcode",
        binaries=("command-code", "commandcode", "cmdc", "cmd"),
        user_dir=".commandcode",
        skill_subdir=None,
        central_skills=True,
        agent_subdir="agents",
        project_agent_dir=".commandcode/agents",
        agent_format="commandcode",
    ),
    "grok": HarnessSpec(
        name="grok",
        binaries=("grok",),
        user_dir=".grok",
        companions_subdir="rules",
        project_companions_subdir=".grok/rules",
        skill_subdir=None,
        central_skills=True,
        agent_subdir="agents",
        project_agent_dir=".grok/agents",
        agent_format="grok",
    ),
    "fx": HarnessSpec(
        name="fx",
        binaries=("fx",),
        user_dir=".fx",
        copy_mode=True,
        agent_subdir="agents",
        project_agent_dir=".fx/agents",
        agent_format="fx",
    ),
    "agy": HarnessSpec(
        name="agy",
        binaries=("agy",),
        user_dir=".gemini/config",
        user_memory=("AGENTS.md", "GEMINI.md"),
        project_memory=("AGENTS.md",),
    ),
    "agents": HarnessSpec(
        name="agents",
        binaries=(),
        user_dir=".agents",
        user_memory=(),
        project_memory=(),
    ),
}


@dataclasses.dataclass(frozen=True)
class PlanItem:
    kind: Literal["symlink_file", "copy_file", "symlink_dir", "copy_dir", "rendered_file"]
    dst: Path
    src: Path | None = None
    content: bytes | None = None
    prune_empty_parent: bool = False


def _unquote(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def parse_agent(path: Path) -> tuple[dict[str, str], str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{path}: missing opening frontmatter ---")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError(f"{path}: unclosed frontmatter ---") from exc
    meta: dict[str, str] = {}
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        k, sep, v = raw.partition(":")
        if not sep:
            raise ValueError(f"{path}: malformed frontmatter line {raw!r}")
        meta[k.strip()] = _unquote(v)
    body = "\n".join(lines[end + 1 :]).lstrip("\n").rstrip() + "\n"
    return meta, body


def _toml_multiline(text: str) -> str:
    if "'''" not in text:
        return f"'''\n{text}'''"
    escaped = text.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    return f'"""\n{escaped}"""'


def render_agent_files(path: Path, fmt: AgentFormat) -> list[tuple[str, bytes]]:
    meta, body = parse_agent(path)
    name = meta["name"]
    desc = meta["description"]
    readonly = meta.get("access") == "read-only"

    if fmt == "claude":
        if readonly:
            header = (
                f"---\nname: {name}\ndescription: {json.dumps(desc)}\n"
                "tools: Read, Grep, Glob, Bash\n"
                "disallowedTools: Write, Edit, NotebookEdit\n---\n\n"
            )
        else:
            header = (
                f"---\nname: {name}\ndescription: {json.dumps(desc)}\n"
                "tools: Read, Write, Edit, Grep, Glob, Bash\n---\n\n"
            )
        return [(f"{name}.md", (header + body).encode("utf-8"))]

    if fmt == "commandcode":
        if readonly:
            header = (
                f"---\nname: {name}\ndescription: {json.dumps(desc)}\n"
                "tools: read_file, read_directory, grep, glob, shell_command\n"
                "disallowedTools: edit_file, write_file\n---\n\n"
            )
        else:
            header = (
                f"---\nname: {name}\ndescription: {json.dumps(desc)}\n"
                "tools: read_file, read_directory, edit_file, write_file, grep, glob, shell_command\n---\n\n"
            )
        return [(f"{name}.md", (header + body).encode("utf-8"))]

    if fmt == "opencode":
        # OpenCode 2 evaluates global rules before agent rules (last-match-wins).
        # Never emit wildcard allow rules that would override a user's global safety denies.
        if readonly:
            perms = (
                "permissions:\n"
                "  - action: edit\n"
                '    resource: "*"\n'
                "    effect: deny\n"
                "  - action: subagent\n"
                '    resource: "*"\n'
                "    effect: deny\n"
            )
        else:
            perms = ""
        text = f"---\ndescription: {json.dumps(desc)}\nmode: subagent\n{perms}---\n\n{body}"
        return [(f"{name}.md", text.encode("utf-8"))]

    if fmt == "grok":
        if readonly:
            header = (
                f"---\nname: {name}\ndescription: {json.dumps(desc)}\nreadonly: true\n"
                "tools:\n  - read_file\n  - grep_search\n  - list_dir\n  - bash\n"
                "disallowedTools:\n  - write_file\n  - edit_file\n  - create_file\n  - delete_file\n---\n\n"
            )
        else:
            header = f"---\nname: {name}\ndescription: {json.dumps(desc)}\n---\n\n"
        return [(f"{name}.md", (header + body).encode("utf-8"))]

    if fmt == "codex":
        sandbox = "read-only" if readonly else "workspace-write"
        text = (
            f"name = {json.dumps(name)}\n"
            f"description = {json.dumps(desc)}\n"
            f"sandbox_mode = {json.dumps(sandbox)}\n"
            f"developer_instructions = {_toml_multiline(body)}\n"
        )
        if tomllib is not None:
            tomllib.loads(text)
        return [(f"{name}.toml", text.encode("utf-8"))]

    if fmt == "fx":
        if readonly:
            profile: dict[str, object] = {
                "description": desc,
                "tools": ["read_file", "grep_files", "glob_files", "shell", "read_tool_result"],
                "mcp_servers": [],
                "prompt": "append",
            }
        else:
            profile = {
                "description": desc,
                "tools": [
                    "read_file",
                    "grep_files",
                    "glob_files",
                    "write_file",
                    "edit_file",
                    "shell",
                    "read_tool_result",
                    "skill",
                ],
                "prompt": "append",
            }
        profile_bytes = (json.dumps(profile, indent=2) + "\n").encode("utf-8")
        return [
            (f"{name}/profile.json", profile_bytes),
            (f"{name}/prompt.md", body.encode("utf-8")),
        ]

    raise ValueError(f"unsupported agent format: {fmt}")


def _check_skill_mirrors(repo_root: Path = REPO_ROOT) -> list[str]:
    drift: list[str] = []
    for dst_rel, src_rel in sorted(SKILL_MIRRORS.items()):
        src = repo_root / src_rel
        dst = repo_root / dst_rel
        if not src.is_file():
            drift.append(f"missing source: {src_rel}")
        elif dst.is_symlink() or not dst.is_file() or dst.read_bytes() != src.read_bytes():
            drift.append(f"stale mirror: {dst_rel} != {src_rel}")
    return drift


def _tree_snapshot(root: Path) -> dict[str, bytes]:
    snap: dict[str, bytes] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        base = Path(dirpath)
        dirnames[:] = sorted(
            d for d in dirnames if d not in IGNORE_CACHE and not _is_reparse_point(base / d)
        )
        for fname in sorted(filenames):
            fpath = base / fname
            if fpath.suffix in IGNORE_SUFFIXES or _is_reparse_point(fpath):
                continue
            rel = fpath.relative_to(root).as_posix()
            snap[rel] = fpath.read_bytes()
    return snap


def _trees_equal(src: Path, dst: Path) -> bool:
    if not dst.is_dir() or dst.is_symlink():
        return False
    return _tree_snapshot(src) == _tree_snapshot(dst)


def _is_reparse_point(path: Path) -> bool:
    """Symlinks, junctions, and other Windows reparse points can redirect writes."""
    if path.is_symlink():
        return True
    is_junction = getattr(path, "is_junction", None)
    if is_junction is not None and is_junction():
        return True
    if os.name == "nt":
        try:
            return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except (OSError, AttributeError):
            return False
    return False


def _remove_entry(path: Path) -> None:
    """Remove a file or link without ever following it into a directory target."""
    if _is_reparse_point(path):
        try:
            path.unlink()
        except OSError:
            os.rmdir(path)
    elif path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def _default_mode(perm: int) -> int:
    mask = os.umask(0)
    os.umask(mask)
    return perm & ~mask


def _assert_within_root(root: Path, dst: Path) -> None:
    resolved_root = root.resolve()
    rel = dst.relative_to(root)
    cur = root
    for part in rel.parts[:-1]:
        cur = cur / part
        if _is_reparse_point(cur):
            raise ValueError(f"refusing symlinked or junctioned parent inside project root: {cur}")
        if not os.path.lexists(cur):
            break
    probe = dst.parent
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    try:
        probe.resolve().relative_to(resolved_root)
    except (ValueError, OSError, RuntimeError) as exc:
        raise ValueError(f"target escapes project root: {dst}") from exc


def _blocking_ancestor(dst: Path) -> Path | None:
    """Nearest existing ancestor that is not a directory, so mkdir below it would fail."""
    for parent in dst.parents:
        if parent.is_symlink() and not parent.is_dir():
            return parent
        if not os.path.lexists(parent):
            continue
        return None if parent.is_dir() else parent
    return None


def _ensure_parent(dst: Path) -> None:
    blocker = _blocking_ancestor(dst)
    if blocker is not None:
        print(f"removed blocking path: {blocker}")
        _remove_entry(blocker)
    dst.parent.mkdir(parents=True, exist_ok=True)


def _write_atomic(dst: Path, data: bytes) -> None:
    _ensure_parent(dst)
    fd, tmp_name = tempfile.mkstemp(dir=dst.parent, prefix=".lowheat-", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.chmod(tmp, _default_mode(0o666))
        os.replace(tmp, dst)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def _copy_tree_atomic(src: Path, dst: Path) -> None:
    _ensure_parent(dst)
    stage = Path(tempfile.mkdtemp(dir=dst.parent, prefix=".lowheat-dir-"))
    try:
        os.chmod(stage, _default_mode(0o777))
        for rel, data in _tree_snapshot(src).items():
            target = stage / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        if os.path.lexists(dst):
            _remove_entry(dst)
        os.replace(stage, dst)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def _skills() -> list[Path]:
    return sorted(p for p in SKILLS_SRC_DIR.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def _agents() -> list[Path]:
    return sorted(AGENTS_SRC_DIR.glob("*.md"))


@functools.lru_cache(maxsize=1)
def symlinks_supported() -> bool:
    """Probe once: some Windows setups deny symlink creation without privilege."""
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "target"
        link = Path(tmp) / "link"
        target.write_text("probe", encoding="utf-8")
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            return False
        return link.is_symlink()


def detect_harnesses(home: Path) -> list[str]:
    found: list[str] = []
    for name, spec in HARNESSES.items():
        if name == "agents":
            continue
        bins = tuple(b for b in spec.binaries if not (os.name == "nt" and b == "cmd"))
        if any(shutil.which(b) for b in bins) or (home / spec.user_dir).exists():
            found.append(name)
    return found


def resolve_harnesses(requested: list[str], home: Path, scope: str) -> list[HarnessSpec]:
    names: list[str] = []
    for raw in requested:
        for token in raw.split(","):
            t = token.strip().lower()
            if not t:
                continue
            if t == "all":
                names.extend(HARNESSES.keys())
            elif t == "auto":
                names.extend(detect_harnesses(home))
                if scope == "user":
                    names.append("agents")
            elif t in HARNESSES:
                names.append(t)
            else:
                raise ValueError(f"unknown harness: {t!r} (valid: {', '.join(HARNESSES)})")

    if scope == "user" and any(HARNESSES[n].central_skills for n in names) and "agents" not in names:
        names.append("agents")

    seen: set[str] = set()
    ordered: list[HarnessSpec] = []
    for n in names:
        if n not in seen:
            seen.add(n)
            ordered.append(HARNESSES[n])
    return ordered


def build_plan(specs: list[HarnessSpec], scope: str, home: Path, project_root: Path | None) -> list[PlanItem]:
    items: dict[Path, PlanItem] = {}
    skills = _skills()
    agents = _agents()

    def add(item: PlanItem) -> None:
        items.setdefault(item.dst, item)

    if scope == "user":
        for spec in specs:
            base = home / spec.user_dir
            file_kind: Literal["copy_file", "symlink_file"] = (
                "copy_file" if spec.copy_mode or not symlinks_supported() else "symlink_file"
            )
            dir_kind: Literal["copy_dir", "symlink_dir"] = (
                "copy_dir" if spec.copy_mode or not symlinks_supported() else "symlink_dir"
            )

            for mem in spec.user_memory:
                add(PlanItem(file_kind, base / mem, src=CONTRACT_DIR / "AGENTS.md"))
            if spec.user_memory:
                comp_base = base / spec.companions_subdir if spec.companions_subdir else base
                for comp in COMPANIONS:
                    add(PlanItem(file_kind, comp_base / comp, src=CONTRACT_DIR / comp))
            if spec.skill_subdir:
                for skill in skills:
                    add(PlanItem(dir_kind, base / spec.skill_subdir / skill.name, src=skill))
            if spec.agent_subdir and spec.agent_format != "none":
                for agent in agents:
                    for rel_name, data in render_agent_files(agent, spec.agent_format):
                        add(
                            PlanItem(
                                "rendered_file",
                                base / spec.agent_subdir / rel_name,
                                content=data,
                                prune_empty_parent=(spec.agent_format == "fx"),
                            )
                        )
    else:
        assert project_root is not None
        for spec in specs:
            for mem in spec.project_memory:
                add(PlanItem("copy_file", project_root / mem, src=CONTRACT_DIR / "AGENTS.md"))
            if spec.project_memory:
                comp_base = (
                    project_root / spec.project_companions_subdir
                    if spec.project_companions_subdir
                    else project_root
                )
                for comp in COMPANIONS:
                    add(PlanItem("copy_file", comp_base / comp, src=CONTRACT_DIR / comp))
            if spec.project_skill_dir:
                for skill in skills:
                    add(PlanItem("copy_dir", project_root / spec.project_skill_dir / skill.name, src=skill))
            if spec.project_agent_dir and spec.agent_format != "none":
                for agent in agents:
                    for rel_name, data in render_agent_files(agent, spec.agent_format):
                        add(
                            PlanItem(
                                "rendered_file",
                                project_root / spec.project_agent_dir / rel_name,
                                content=data,
                                prune_empty_parent=(spec.agent_format == "fx"),
                            )
                        )
        for skill in skills:
            add(PlanItem("copy_dir", project_root / ".agents" / "skills" / skill.name, src=skill))

    return list(items.values())


def _is_repo_symlink(path: Path, repo_root: Path) -> bool:
    if not path.is_symlink():
        return False
    try:
        target = Path(os.readlink(path))
        resolved = target if target.is_absolute() else (path.parent / target)
        resolved.resolve(strict=False).relative_to(repo_root.resolve())
        return True
    except (ValueError, RuntimeError, OSError):
        return False


def _status(item: PlanItem, repo_root: Path) -> Literal["unchanged", "install", "update", "conflict"]:
    dst = item.dst
    if _blocking_ancestor(dst) is not None:
        return "conflict"
    exists = os.path.lexists(dst)

    if item.kind in ("symlink_file", "symlink_dir"):
        assert item.src is not None
        if not exists:
            return "install"
        if dst.is_symlink():
            if os.readlink(dst) == str(item.src):
                return "unchanged"
            if _is_repo_symlink(dst, repo_root):
                return "update"
            return "conflict"
        same = (
            dst.is_file()
            and dst.read_bytes() == item.src.read_bytes()
            if item.kind == "symlink_file"
            else dst.is_dir() and _trees_equal(item.src, dst)
        )
        return "update" if same else "conflict"

    if item.kind == "copy_file":
        assert item.src is not None
        if not exists:
            return "install"
        if dst.is_symlink():
            return "update" if _is_repo_symlink(dst, repo_root) else "conflict"
        if not dst.is_file():
            return "conflict"
        return "unchanged" if dst.read_bytes() == item.src.read_bytes() else "conflict"

    if item.kind == "rendered_file":
        assert item.content is not None
        if not exists:
            return "install"
        if dst.is_symlink() or not dst.is_file():
            return "conflict"
        return "unchanged" if dst.read_bytes() == item.content else "conflict"

    if item.kind == "copy_dir":
        assert item.src is not None
        if not exists:
            return "install"
        if dst.is_symlink():
            return "update" if _is_repo_symlink(dst, repo_root) else "conflict"
        if not dst.is_dir():
            return "conflict"
        return "unchanged" if _trees_equal(item.src, dst) else "conflict"

    raise AssertionError(f"unexpected kind: {item.kind}")


def _is_owned_for_uninstall(item: PlanItem, repo_root: Path) -> bool:
    dst = item.dst
    if not os.path.lexists(dst):
        return False
    if item.kind in ("symlink_file", "symlink_dir"):
        return _is_repo_symlink(dst, repo_root)
    if _is_repo_symlink(dst, repo_root):
        return True
    if item.kind == "copy_file":
        assert item.src is not None
        return not dst.is_symlink() and dst.is_file() and dst.read_bytes() == item.src.read_bytes()
    if item.kind == "rendered_file":
        assert item.content is not None
        return not dst.is_symlink() and dst.is_file() and dst.read_bytes() == item.content
    if item.kind == "copy_dir":
        assert item.src is not None
        return _trees_equal(item.src, dst)
    return False


def _apply_item(item: PlanItem) -> None:
    dst = item.dst
    if item.kind in ("symlink_file", "symlink_dir"):
        assert item.src is not None
        _ensure_parent(dst)
        if os.path.lexists(dst):
            _remove_entry(dst)
        dst.symlink_to(item.src)
    elif item.kind == "copy_file":
        assert item.src is not None
        if dst.is_dir() or dst.is_symlink() or _is_reparse_point(dst):
            _remove_entry(dst)
        _write_atomic(dst, item.src.read_bytes())
    elif item.kind == "rendered_file":
        assert item.content is not None
        if dst.is_dir() or dst.is_symlink() or _is_reparse_point(dst):
            _remove_entry(dst)
        _write_atomic(dst, item.content)
    elif item.kind == "copy_dir":
        assert item.src is not None
        _copy_tree_atomic(item.src, dst)


def prune_legacy(
    specs: list[HarnessSpec],
    home: Path,
    dry_run: bool,
    force: bool,
    repo_root: Path,
) -> int:
    removed = 0
    candidates: list[Path] = []
    for spec in specs:
        base = home / spec.user_dir
        comp_base = base / spec.companions_subdir if spec.companions_subdir else base
        candidates.extend(comp_base / c for c in LEGACY_COMPANIONS)
        for sdir in (spec.skill_subdir, "skills"):
            if sdir:
                candidates.extend(base / sdir / s for s in LEGACY_SKILLS)
                if spec.central_skills:
                    candidates.extend(base / sdir / s.name for s in _skills())
        if spec.agent_subdir:
            candidates.extend(base / spec.agent_subdir / a for a in LEGACY_AGENTS)
        if spec.name == "claude":
            candidates.append(base / "AGENTS.md")

    for path in dict.fromkeys(candidates):
        if _is_repo_symlink(path, repo_root):
            print(f"{'would prune' if dry_run else 'pruned'}: {path}")
            if not dry_run:
                path.unlink()
            removed += 1
        elif path.exists() and not path.is_symlink():
            if not force:
                print(f"skipped legacy (non-symlink; pass --force to prune): {path}")
                continue
            print(f"{'would prune' if dry_run else 'pruned'}: {path}")
            if not dry_run:
                _remove_entry(path)
            removed += 1
    return removed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install lowheat v2 contract, skills, and subagents.")
    parser.add_argument("--harness", action="append", default=[], help="Harness name(s), 'auto', or 'all'.")
    parser.add_argument("--scope", choices=("user", "project"), default="user")
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--root", type=Path, default=None, help="Target repo for --scope project.")
    parser.add_argument("--dry-run", action="store_true", help="Show planned changes without writing.")
    parser.add_argument(
        "--check", action="store_true", help="Read-only: exit 1 if any mirror or target is missing/drifted."
    )
    parser.add_argument("--force", action="store_true", help="Overwrite foreign files/dirs (and prune non-symlink legacy files).")
    parser.add_argument(
        "--uninstall", action="store_true", help="Remove owned installs; foreign files are kept unless --force."
    )
    parser.add_argument("--prune-legacy", action="store_true", help="Remove v1 artifacts in user scope.")
    parser.add_argument("--list-harnesses", action="store_true", help="Print supported harness names.")
    parser.add_argument("--detect", action="store_true", help="Print harnesses detected on this machine.")
    args = parser.parse_args(argv)

    home = args.home.expanduser().resolve()
    if args.list_harnesses:
        for name in HARNESSES:
            print(name)
        return 0
    if args.detect:
        for name in detect_harnesses(home):
            print(name)
        return 0

    if args.check and args.uninstall:
        print("error: --check cannot be combined with --uninstall", file=sys.stderr)
        return 2
    if home.exists() and not home.is_dir():
        print(f"error: --home is not a directory: {home}", file=sys.stderr)
        return 2

    project_root: Path | None = None
    if args.scope == "project":
        if args.root is None:
            print("error: --scope project requires --root PATH", file=sys.stderr)
            return 2
        project_root = args.root.expanduser().resolve()
        if not project_root.exists():
            print(f"error: project root does not exist: {project_root}", file=sys.stderr)
            return 1
        if not project_root.is_dir():
            print(f"error: project root is not a directory: {project_root}", file=sys.stderr)
            return 1
        if project_root.is_relative_to(REPO_ROOT.resolve()):
            print("error: refusing --scope project inside the lowheat checkout", file=sys.stderr)
            return 1

    requested = args.harness or ["auto"]
    try:
        specs = resolve_harnesses(requested, home, args.scope)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not specs:
        print("error: no matching harnesses detected; pass --harness <name>", file=sys.stderr)
        return 1

    plan = build_plan(specs, args.scope, home, project_root)
    if args.scope == "user" and not args.uninstall and not symlinks_supported() and any(
        not spec.copy_mode for spec in specs
    ):
        print("note: symlink creation is not permitted here; installing copies (re-run with --force after updating lowheat)")
    if project_root is not None:
        for item in plan:
            try:
                _assert_within_root(project_root, item.dst)
            except ValueError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 1

    if args.uninstall:
        # Decide ownership for every planned target before deleting any shared link.
        owned_map = [(item, _is_owned_for_uninstall(item, REPO_ROOT)) for item in plan]
        for item, owned in owned_map:
            if not os.path.lexists(item.dst):
                continue
            if not owned and not args.force:
                print(f"kept (foreign): {item.dst}")
                continue
            print(f"{'would remove' if args.dry_run else 'removed'}: {item.dst}")
            if not args.dry_run:
                _remove_entry(item.dst)
                if item.prune_empty_parent:
                    parent = item.dst.parent
                    if parent.is_dir() and not any(parent.iterdir()):
                        parent.rmdir()
        if args.prune_legacy and args.scope == "user":
            prune_legacy(specs, home, args.dry_run, args.force, REPO_ROOT)
        return 0

    mirror_drift = _check_skill_mirrors(REPO_ROOT)
    statuses = [(item, _status(item, REPO_ROOT)) for item in plan]
    conflicts = [item.dst for item, st in statuses if st == "conflict"]

    if args.check:
        drift = [*mirror_drift, *(f"{st}: {item.dst}" for item, st in statuses if st != "unchanged")]
        for line in drift:
            print(line)
        if not drift:
            print("all selected paths match")
        return 1 if drift else 0

    if mirror_drift:
        for line in mirror_drift:
            print(f"error: {line}", file=sys.stderr)
        print(f'run "{sys.executable}" scripts/build.py before installing', file=sys.stderr)
        return 1

    if conflicts and not args.force:
        for path in conflicts:
            print(f"conflict (use --force to replace): {path}", file=sys.stderr)
        if not args.dry_run:
            return 1

    for item, st in statuses:
        if st == "unchanged":
            print(f"unchanged: {item.dst}")
            continue
        if st == "conflict" and not args.force:
            continue
        action = "replace" if st == "conflict" else st
        print(f"{'would ' + action if args.dry_run else action}: {item.dst}")
        if not args.dry_run:
            _apply_item(item)

    if args.prune_legacy and args.scope == "user":
        prune_legacy(specs, home, args.dry_run, args.force, REPO_ROOT)
    return 1 if (conflicts and not args.force) else 0


if __name__ == "__main__":
    sys.exit(main())
