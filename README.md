# lowheat

A lean, zero-hook operating contract, skill pair, and read-only review setup for daily AI coding harnesses.

## Design Principles

- **Small always-loaded core:** `contract/AGENTS.md` stays under 6 KB (~1,500 tokens) so models follow it reliably and never hit per-file truncation caps.
- **Single source of truth:** Edit only `contract/` and `.agents/skills/*/SKILL.md`. `scripts/build.py` generates all skill reference mirrors, and both `install.py` and CI enforce mirror parity.
- **Zero runtime hooks:** No `PreToolUse` shell wrappers, no latency tax, and no permission-bypass surface.
- **Evidence-based engineering:** Smallest complete diffs, verified test outputs, explicit approval gates, and independent read-only review for high-risk work.

## Layout

```text
contract/
  AGENTS.md              # Always-loaded core contract (<= 6 KB)
  loop.md                # Work loop, bounded retries, fan-out, handover (<= 3.5 KB)
  review.md              # Evidence-backed review & ship gate (<= 4.5 KB)
  agents/                # Canonical subagents: builder, reviewer, auditor
.agents/skills/
  agents-contract/       # Core execution & handover router (+ generated references/)
  ship-check-contract/   # Independent review & audit router (+ generated references/)
scripts/build.py         # Syncs & verifies .agents/skills/*/references/*
install.py               # Installs/checks/uninstalls across Tier-1 harnesses
```

## Quick Start

Requires Python 3.11+ (on Windows use `python` if `python3` is not on PATH).

Install into all detected Tier-1 harnesses in your user home:

```bash
python3 install.py --harness auto
```

Common operations:

```bash
# Inspect detected harnesses or preview changes
python3 install.py --detect
python3 install.py --harness auto --dry-run

# Verify skill mirrors and installed surfaces match this checkout (read-only)
python3 install.py --harness auto --check

# Upgrade from lowheat v1 and prune old artifacts (--force also removes legacy copies/renders)
python3 install.py --harness auto --force --prune-legacy

# Portable project-scope install (copies files into an existing repo; no absolute symlinks)
# Existing AGENTS.md/CLAUDE.md are conflicts, not upgrades: merge or back them up before --force
python3 install.py --harness claude,codex --scope project --root /path/to/repo

# Remove owned installs cleanly
python3 install.py --harness all --uninstall
```

You can also install the two skills directly with any Agent-Skills-compatible CLI; they are designed as a pair, so install both:

```bash
npx skills add malikshi/lowheat
```

See [HARNESSES.md](HARNESSES.md) for the exact paths and per-harness formats.

## Development & Verification

After editing any file under `contract/`:

```bash
python3 scripts/build.py
python3 scripts/build.py --check
python3 -m unittest discover -s tests -v
```

Verify live CLI discovery after installing: `opencode debug agents`, `grok inspect`, `/agents` in Claude Code / Command Code, `/subagents` in Codex, and `/skills` in `fx`.

## License

MIT — see [LICENSE](LICENSE).
