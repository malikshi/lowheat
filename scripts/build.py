#!/usr/bin/env python3
"""Generate and verify skill reference mirrors from canonical contract/ sources."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

MIRRORS: dict[str, str] = {
    ".agents/skills/agents-contract/references/contract.md": "contract/AGENTS.md",
    ".agents/skills/agents-contract/references/loop.md": "contract/loop.md",
    ".agents/skills/agents-contract/references/builder.md": "contract/agents/builder.md",
    ".agents/skills/ship-check-contract/references/review.md": "contract/review.md",
    ".agents/skills/ship-check-contract/references/builder.md": "contract/agents/builder.md",
    ".agents/skills/ship-check-contract/references/reviewer.md": "contract/agents/reviewer.md",
    ".agents/skills/ship-check-contract/references/auditor.md": "contract/agents/auditor.md",
}

SKILL_REF_DIRS: tuple[str, ...] = (
    ".agents/skills/agents-contract/references",
    ".agents/skills/ship-check-contract/references",
)


def _write_atomic(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_dir() and not target.is_symlink():
        shutil.rmtree(target)
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=".build-", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp_path, target)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def sync_mirrors(repo_root: Path = REPO_ROOT, check: bool = False) -> list[str]:
    """Sync or verify all generated skill reference mirrors. Returns drift/action log."""
    expected_targets = {repo_root / rel for rel in MIRRORS}
    findings: list[str] = []

    for dst_rel, src_rel in sorted(MIRRORS.items()):
        src = repo_root / src_rel
        dst = repo_root / dst_rel
        if not src.is_file():
            findings.append(f"missing source: {src_rel}")
            continue
        expected = src.read_bytes()
        if dst.is_symlink() or not dst.is_file():
            current = None
        else:
            current = dst.read_bytes()
        if current != expected:
            if check:
                findings.append(f"drift: {dst_rel} != {src_rel}")
            else:
                _write_atomic(dst, expected)
                findings.append(f"synced: {dst_rel}")

    for ref_dir_rel in SKILL_REF_DIRS:
        ref_dir = repo_root / ref_dir_rel
        if not ref_dir.is_dir():
            continue
        for entry in sorted(ref_dir.iterdir()):
            if entry not in expected_targets:
                rel = entry.relative_to(repo_root).as_posix()
                if check:
                    findings.append(f"stray mirror: {rel}")
                else:
                    if entry.is_dir() and not entry.is_symlink():
                        shutil.rmtree(entry)
                    else:
                        entry.unlink()
                    findings.append(f"removed stray: {rel}")

    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or check generated skill mirrors.")
    parser.add_argument("--check", action="store_true", help="Exit 1 on drift without writing.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root path.")
    args = parser.parse_args(argv)

    results = sync_mirrors(repo_root=args.root.resolve(), check=args.check)
    for line in results:
        print(line)
    if args.check:
        return 1 if results else 0
    if any(line.startswith("missing source:") for line in results):
        return 1
    if not results:
        print("unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
