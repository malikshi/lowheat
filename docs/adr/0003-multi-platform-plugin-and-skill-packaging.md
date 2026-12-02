# 0003 — Multi-platform plugin and skill packaging from a single contract source

- Status: accepted
- Date: 2026-12-03

## Context

`lowheat` originally shipped only via `python3 install.py` across 26 harnesses.
Launching as a production distribution requires supporting three additional
native install channels alongside `install.py`:

- Agent Skills / `skills.sh` (`npx skills add malikshi/lowheat`, including
  single-skill `--skill <name>` installs)
- Claude Code plugin marketplace (`/plugin install lowheat --marketplace
  malikshi/lowheat`, validated with `claude plugin validate --strict` and
  `--profile directory`)
- Codex plugin marketplace (`codex plugin marketplace add` / `codex plugin add
  lowheat@lowheat`)

Four naive packaging approaches were evaluated and rejected:

1. **Per-platform skill trees** (for example `skills/` for Claude,
   `.codex/skills/` for Codex, and `.agents/skills/` for `npx skills` and
   `install.py`) would duplicate every `SKILL.md` and helper script across
   three directories and invite silent drift.
2. **Relative links outside a skill directory** (pointing from a skill at
   `../../../contract/*.md`) break standalone `npx skills add malikshi/lowheat
   --skill <name>` installs, which copy only the selected skill directory.
3. **Plugin hooks** in Claude Code or Codex manifests would reintroduce the
   retired shell-hook surface — fragile cross-platform shims, fail-open stale
   pointers, and Codex hook-trust prompts — violating `lowheat`'s
   instruction-only enforcement model.
4. **Placeholder binary icons** committed solely to populate optional directory
   metadata would add unowned binary assets before the repository owner picks a
   permanent icon, even though strict validation permits omitting an icon.

## Decision

We package all four distribution channels from one canonical source tree with
mechanical mirroring and zero hooks:

1. **`contract/` remains the single source of truth.** `install.py`
   mechanically syncs every skill `references/*.md` mirror and every Claude
   plugin subagent render under `agents/*.md` (`reviewer.md`,
   `review-finder.md`, `auditor.md`, `builder.md`) from `contract/*.md` and
   `contract/agents/*.md`. Mirrors and rendered plugin agents are never edited
   by hand.
2. **`.agents/skills/` stays the single canonical skill tree.** All four
   channels point at the same four directories (`agents-contract`,
   `agent-teams-contract`, `ship-check-contract`,
   `session-continuity-contract`): `npx skills` discovers
   `.agents/skills/*`, `.claude-plugin/plugin.json` declares
   `"skills": "./.agents/skills"`, `.codex-plugin/plugin.json` declares
   `"skills": "./.agents/skills/"`, and `install.py` links or copies them per
   harness. Zero duplicate skill trees exist.
3. **Each skill bundles the exact references it routes to.** Standalone
   `npx skills add --skill <name>` installs carry zero dead links:
   - `agents-contract/references/` mirrors `contract/AGENTS.md` (as
     `contract.md`), `contract/RTK.md` (as `commands.md`), and `codedna.md`,
     `semble.md`, `caveman.md`, `ponytail.md`, `loop.md`, and `review.md`.
   - `agent-teams-contract/references/` mirrors `contract/agents/{builder,auditor,reviewer,review-finder}.md`
     plus `contract/loop.md` and `contract/review.md`.
   - `ship-check-contract/references/` mirrors `contract/agents/{builder,auditor,reviewer,review-finder}.md`
     plus `contract/review.md`.
   - `session-continuity-contract/references/` mirrors `contract/loop.md`.
4. **Both plugins stay zero-hook and omit a placeholder icon.** Neither
   `.claude-plugin/plugin.json` nor `.codex-plugin/plugin.json` registers hooks
   or commits a temporary binary icon until the owner chooses a permanent
   directory icon. The Codex plugin relies on the bundled
   `agent-teams-contract/references/*.md` (and
   `ship-check-contract/references/*.md`) runtime role bodies, while native
   `~/.codex/agents/*.toml` subagent files with `sandbox_mode` remain managed
   by `python3 install.py --harness codex`.

## Consequences

- Editing any contract or canonical subagent requires changing only one file
  under `contract/` and running `python3 install.py` to refresh every mirror
  and plugin agent render.
- Single-skill `npx skills` installs, Claude Code plugin installs, Codex plugin
  installs, and 26-harness `install.py` installs stay byte-aligned without
  duplicated skill trees or shell hooks.
- Duplicating `.agents/skills/` into platform-specific skill directories, hand-
  editing `references/*.md` or `agents/*.md`, or adding hooks to plugin
  manifests is forbidden.
- Enforced mechanically by `python3 install.py --check` (read-only drift check
  across mirrors and plugin renders) and `tests/test_docs.py` (byte equality
  between sources and mirrors, reference link existence, and plugin manifest
  guardrails).
