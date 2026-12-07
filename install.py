#!/usr/bin/env python3
"""Install, verify, or uninstall lowheat contract, skills, and subagents for Tier-1 harnesses."""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import shutil
import sys
import tempfile
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 fallback
    tomllib = None
from pathlib import Path
from typing import Literal

REPO_ROOT = Path(__file__).resolve().parent
CONTRACT_DIR = REPO_ROOT / "contract"
AGENTS_SRC_DIR = CONTRACT_DIR / "agents"
SKILLS_SRC_DIR = REPO_ROOT / ".agents" / "skills"
COMPANIONS: tuple[str, ...] = ("loop.md", "review.md")
IGNORE_CACHE = frozenset({"__pycache__"})
IGNORE_SUFFIXES = frozenset({".pyc", ".pyo"})

LEGACY_SKILLS: tuple[str, ...] = ("agent-teams-contract", "session-continuity-contract", "delete-comment")
LEGACY_COMPANIONS: tuple[str, ...] = ("RTK.md", "semble.md", "codedna.md", "caveman.md", "ponytail.md")
LEGACY_AGENTS: tuple[str, ...] = ("review-finder.md", "review-finder.toml")

AgentFormat = Literal["none", "claude", "codex", "opencode", "grok"]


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
        user_memory=("AGENTS.md", "CLAUDE.md"),
        project_memory=("AGENTS.md", "CLAUDE.md"),
        agent_subdir="agents",
        project_agent_dir=".claude/agents",
        agent_format="claude",
    ),
    "codex": HarnessSpec(
        name="codex",
        binaries=("codex",),
        user_dir=".codex",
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
        binaries=("cmd", "commandcode"),
        user_dir=".commandcode",
        agent_subdir="agents",
        project_agent_dir=".commandcode/agents",
        agent_format="claude",
    ),
    "grok": HarnessSpec(
        name="grok",
        binaries=("grok",),
        user_dir=".grok",
        companions_subdir="rules",
        project_companions_subdir=".grok/rules",
        agent_subdir="agents",
        project_agent_dir=".grok/agents",
        agent_format="grok",
    ),
    "fx": HarnessSpec(
        name="fx",
        binaries=("fx",),
        user_dir=".fx",
        copy_mode=True,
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
        meta[k.strip()] = v.strip().strip("\"'")
    body = "\n".join(lines[end + 1 :]).lstrip("\n").rstrip() + "\n"
    return meta, body


def _toml_multiline(text: str) -> str:
    if "'''" not in text:
        return f"'''\n{text}'''"
    escaped = text.replace("\\", "\\\\").replace('"""', '\\"\\"\\"')
    return f'"""\n{escaped}"""'


def render_agent(path: Path, fmt: AgentFormat) -> tuple[str, bytes]:
    meta, body = parse_agent(path)
    name = meta["name"]
    desc = meta["description"]
    readonly = meta.get("access") == "read-only"

    if fmt == "claude":
        tools = "Read, Grep, Glob, Bash" if readonly else "Read, Write, Edit, Grep, Glob, Bash"
        text = f"---\nname: {name}\ndescription: {json.dumps(desc)}\ntools: {tools}\n---\n\n{body}"
        return f"{name}.md", text.encode("utf-8")

    if fmt == "opencode":
        perm = (
            "permission:\n  edit: deny\n  write: deny\n  bash: allow\n"
            if readonly
            else "permission:\n  edit: allow\n  write: allow\n  bash: allow\n"
        )
        text = f"---\ndescription: {json.dumps(desc)}\nmode: subagent\n{perm}---\n\n{body}"
        return f"{name}.md", text.encode("utf-8")

    if fmt == "grok":
        if readonly:
            header = (
                f"---\nname: {name}\ndescription: {json.dumps(desc)}\nreadonly: true\n"
                "tools:\n  - read_file\n  - grep_search\n  - list_dir\n  - bash\n"
                "disallowedTools:\n  - write_file\n  - edit_file\n  - create_file\n  - delete_file\n---\n\n"
            )
        else:
            header = f"---\nname: {name}\ndescription: {json.dumps(desc)}\n---\n\n"
        return f"{name}.md", (header + body).encode("utf-8")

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
        return f"{name}.toml", text.encode("utf-8")

    raise ValueError(f"unsupported agent format: {fmt}")


def _tree_snapshot(root: Path) -> dict[str, bytes]:
    snap: dict[str, bytes] = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_CACHE)
        base = Path(dirpath)
        for fname in sorted(filenames):
            fpath = base / fname
            if fpath.suffix in IGNORE_SUFFIXES:
                continue
            rel = fpath.relative_to(root).as_posix()
            snap[rel] = fpath.read_bytes()
    return snap


def _trees_equal(src: Path, dst: Path) -> bool:
    if not dst.is_dir() or dst.is_symlink():
        return False
    return _tree_snapshot(src) == _tree_snapshot(dst)


def _assert_within_root(root: Path, dst: Path) -> None:
    resolved_root = root.resolve()
    rel = dst.relative_to(root)
    cur = root
    for part in rel.parts[:-1]:
        cur = cur / part
        if cur.is_symlink():
            raise ValueError(f"refusing symlinked parent inside project root: {cur}")
    if dst.parent.exists():
        dst.parent.resolve().relative_to(resolved_root)


def _write_atomic(dst: Path, data: bytes) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=dst.parent, prefix=".lowheat-", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp, dst)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def _copy_tree_atomic(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(dir=dst.parent, prefix=".lowheat-dir-"))
    try:
        for rel, data in _tree_snapshot(src).items():
            target = stage / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        if dst.is_symlink() or dst.is_file():
            dst.unlink()
        elif dst.is_dir():
            shutil.rmtree(dst)
        os.replace(stage, dst)
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def _skills() -> list[Path]:
    return sorted(p for p in SKILLS_SRC_DIR.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())


def _agents() -> list[Path]:
    return sorted(AGENTS_SRC_DIR.glob("*.md"))


def detect_harnesses(home: Path) -> list[str]:
    found: list[str] = []
    for name, spec in HARNESSES.items():
        if name == "agents":
            continue
        if any(shutil.which(b) for b in spec.binaries) or (home / spec.user_dir).exists():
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
            file_kind: Literal["copy_file", "symlink_file"] = "copy_file" if spec.copy_mode else "symlink_file"
            dir_kind: Literal["copy_dir", "symlink_dir"] = "copy_dir" if spec.copy_mode else "symlink_dir"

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
                    fname, data = render_agent(agent, spec.agent_format)
                    add(PlanItem("rendered_file", base / spec.agent_subdir / fname, content=data))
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
            if spec.project_agent_dir and spec.agent_format != "none":
                for agent in agents:
                    fname, data = render_agent(agent, spec.agent_format)
                    add(PlanItem("rendered_file", project_root / spec.project_agent_dir / fname, content=data))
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
    except ValueError:
        return False


def _status(item: PlanItem, repo_root: Path) -> Literal["unchanged", "install", "update", "conflict"]:
    dst = item.dst
    exists = dst.exists() or dst.is_symlink()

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

    if item.kind == "copy_file":
        assert item.src is not None
        if not exists:
            return "install"
        if dst.is_symlink() or not dst.is_file():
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
        if dst.is_symlink() or not dst.is_dir():
            return "conflict"
        return "unchanged" if _trees_equal(item.src, dst) else "conflict"

    raise AssertionError(f"unexpected kind: {item.kind}")


def _is_owned_for_uninstall(item: PlanItem, repo_root: Path) -> bool:
    dst = item.dst
    if not (dst.exists() or dst.is_symlink()):
        return False
    if item.kind in ("symlink_file", "symlink_dir"):
        return _is_repo_symlink(dst, repo_root)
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
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.is_symlink() or dst.is_file():
            dst.unlink()
        elif dst.is_dir():
            shutil.rmtree(dst)
        dst.symlink_to(item.src)
    elif item.kind == "copy_file":
        assert item.src is not None
        if dst.is_dir() and not dst.is_symlink():
            shutil.rmtree(dst)
        _write_atomic(dst, item.src.read_bytes())
    elif item.kind == "rendered_file":
        assert item.content is not None
        if dst.is_dir() and not dst.is_symlink():
            shutil.rmtree(dst)
        _write_atomic(dst, item.content)
    elif item.kind == "copy_dir":
        assert item.src is not None
        _copy_tree_atomic(item.src, dst)


def prune_legacy(specs: list[HarnessSpec], home: Path, dry_run: bool, repo_root: Path) -> int:
    removed = 0
    candidates: list[Path] = []
    for spec in specs:
        base = home / spec.user_dir
        comp_base = base / spec.companions_subdir if spec.companions_subdir else base
        candidates.extend(comp_base / c for c in LEGACY_COMPANIONS)
        if spec.skill_subdir:
            candidates.extend(base / spec.skill_subdir / s for s in LEGACY_SKILLS)
        if spec.agent_subdir:
            candidates.extend(base / spec.agent_subdir / a for a in LEGACY_AGENTS)

    for path in dict.fromkeys(candidates):
        if _is_repo_symlink(path, repo_root):
            print(f"{'would prune' if dry_run else 'pruned'}: {path}")
            if not dry_run:
                path.unlink()
            removed += 1
    return removed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Install lowheat v2 contract, skills, and subagents.")
    parser.add_argument("--harness", action="append", default=[], help="Harness name(s), 'auto', or 'all'.")
    parser.add_argument("--scope", choices=("user", "project"), default="user")
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--root", type=Path, default=None, help="Target repo for --scope project.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check", action="store_true", help="Exit 1 if any target is missing or drifted.")
    parser.add_argument("--force", action="store_true", help="Overwrite foreign files/dirs.")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--prune-legacy", action="store_true", help="Remove owned v1 symlinks in user scope.")
    parser.add_argument("--list-harnesses", action="store_true")
    parser.add_argument("--detect", action="store_true")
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

    project_root: Path | None = None
    if args.scope == "project":
        if args.root is None:
            print("error: --scope project requires --root PATH", file=sys.stderr)
            return 2
        project_root = args.root.expanduser().resolve()
        if project_root == REPO_ROOT.resolve():
            print("error: refusing --scope project inside the lowheat checkout itself", file=sys.stderr)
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
            if not (item.dst.exists() or item.dst.is_symlink()):
                continue
            if not owned and not args.force:
                print(f"kept (foreign): {item.dst}")
                continue
            print(f"{'would remove' if args.dry_run else 'removed'}: {item.dst}")
            if not args.dry_run:
                if item.dst.is_symlink() or item.dst.is_file():
                    item.dst.unlink()
                elif item.dst.is_dir():
                    shutil.rmtree(item.dst)
        return 0

    statuses = [(item, _status(item, REPO_ROOT)) for item in plan]
    conflicts = [item.dst for item, st in statuses if st == "conflict"]

    if args.check:
        drift = [f"{st}: {item.dst}" for item, st in statuses if st != "unchanged"]
        for line in drift:
            print(line)
        if not drift:
            print("all selected paths match")
        return 1 if drift else 0

    if conflicts and not args.force:
        for path in conflicts:
            print(f"conflict (use --force to replace): {path}", file=sys.stderr)
        return 1

    for item, st in statuses:
        if st == "unchanged":
            print(f"unchanged: {item.dst}")
            continue
        action = "replace" if st == "conflict" else st
        print(f"{'would ' + action if args.dry_run else action}: {item.dst}")
        if not args.dry_run:
            _apply_item(item)

    if args.prune_legacy and args.scope == "user":
        prune_legacy(specs, home, args.dry_run, REPO_ROOT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
