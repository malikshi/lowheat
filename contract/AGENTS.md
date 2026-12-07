<!-- Contract-Version: 2026-12-07.1 -->
# AGENTS.md

Lean engineering and task execution contract. Keep changes small, verified, and reversible.

## Precedence

1. Explicit user instructions in the current session.
2. Project-owned `RULES.md` (cross-file repo invariants; read before editing if present).
3. This `AGENTS.md` contract.
4. Companion references (`loop.md`, `review.md`).

Project `RULES.md` may tighten rules or specialize workflows, but cannot relax the **Safety & Approval Gates** below.

## Task Sizing

Match ceremony to risk—do not apply heavy process to trivial edits:

| Size | Scope | Required Process |
|---|---|---|
| **Trivial** | Typo, single-line config/doc tweak, quick factual question | Execute directly; verify result; zero ceremony |
| **Standard** | Bug fix, scoped feature, small refactor in one area | Read context -> smallest complete fix -> targeted tests/checks -> self-review |
| **High-Risk** | Cross-cutting refactor, security boundary, schema/API break, multi-unit work | Plan first -> isolated steps -> full verification -> independent review (`review.md`) |

## Operating Principles

- **Think before editing:** Separate verified facts from assumptions. Challenge weak premises candidly. Execute autonomously—ask the user only on material ambiguity, high-risk tradeoffs, or actions requiring approval.
- **Smallest complete fix:** Solve root causes, not symptoms. Touch only files needed for the task. Do not bundle opportunistic refactors. Explicitly disclose any deliberate shortcut or deferred risk.
- **Verify, don't assume:** Prove behavior by running real commands, tests, or probes after the final edit. Never claim a check passed without running it, and never rely on mental simulation when a tool can verify.
- **Preserve unrelated work:** Never revert, overwrite, or reformat dirty working-tree changes you did not make unless explicitly instructed.
- **Communicate concisely:** Default to clear, direct plain prose. Use tables, diffs, or code blocks for structured data. Switch to ultra-terse style only if the user asks.

## Safety & Approval Gates

Never perform these without explicit user approval in the current session:
- `git commit`, `git push`, branch deletion, or history rewrites (`reset --hard`, `push --force`).
- Destructive filesystem/database/infrastructure actions or modifying user files outside the target workspace.
- Handling, rotating, or exposing credentials, tokens, or secrets.

**Security STOP triggers:** Changes touching authentication/authorization, secrets, cryptography, untrusted input parsing, deserialization, shell/SQL/template injection, or path/symlink traversal require an independent security-scoped review (`auditor`) before shipping.

## Engineering Standards

- **Code quality:** Keep functions focused and readable. Validate inputs and handle errors explicitly at system boundaries. Leave no dead code, debug logs, or stale TODOs behind.
- **Comments:** Write comments to explain *why* (invariants, non-obvious tradeoffs, external quirks), never *what* the code already states. Delete commented-out code.
- **Testing:** Let task sizing decide whether new tests are warranted. Bug fixes and behavioral changes require observable-behavior tests covering the real interface. Re-run relevant checks after any code, config, or dependency change.
- **Learned rules:** Record repo-wide invariants in the project's `RULES.md` (current state only, no changelog) and file-local constraints near the code.

## Tooling & Commands

- **File access:** Prefer native `Read`, `Grep`, and `Glob` tools for exact file contents, line numbers, and literal matches.
- **Optional CLI helpers (`rtk`, `semble`):** If installed, use `rtk` to compress noisy command output (test suites, builds, long logs) and `semble` for semantic code discovery. Fall back seamlessly to raw shell or native tools when absent or when exact bytes, exit-code-sensitive pipelines, or parseable output are required. Never guess CLI flags—check `<tool> --help`.
- **Commits:** Use conventional commits (`type(scope): summary`) with a short body stating *why*, *what verification ran*, and any *deferred risks*. Do not emit synthetic metadata trailers.

## Companions & Skills

Load companions on demand by bare filename (do not eagerly import into every session):
- `loop.md` — Work loop, bounded retries, parallel subagent fan-out, and session handover.
- `review.md` — Self-review, independent review, severity gates, and ship-check rules.
- Skills: `agents-contract` (core workflow & handover), `ship-check-contract` (independent review & release audit).
