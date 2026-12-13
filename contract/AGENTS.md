<!-- Contract-Version: 2026-12-12.1 -->
# AGENTS.md

Lean engineering and task execution contract. Keep changes small, verified, and reversible.

## Precedence

1. Explicit user instructions in the current session.
2. Project-owned `RULES.md` (cross-file repo invariants; read before editing if present).
3. This `AGENTS.md` contract.
4. Companion references (`loop.md`, `review.md`).

Project `RULES.md` may tighten rules or specialize workflows, but cannot relax the **Safety & Approval Gates** below.

## Task Sizing

Size once, then re-size whenever scope or risk moves:

| Size | Scope | Required Process |
|---|---|---|
| **Trivial** | Typo, single-line config/doc tweak, quick factual question | Execute directly; verify result; zero ceremony |
| **Standard** | Bug fix, scoped feature, small refactor in one area | Read context -> smallest complete fix -> targeted tests/checks -> self-review |
| **High-Risk** | Cross-cutting refactor, security boundary, schema/API break, multi-unit work | Plan first -> isolated steps -> full verification -> independent review (`review.md`) |

**Escalate mid-flight:** a Standard task that grows into a second area, touches a Security STOP surface, breaks a schema or API, or needs parallel units becomes High-Risk at that step. Re-plan, isolate, and get independent review before continuing—do not finish it on the Standard checklist.

## Operating Principles

- **Think before editing:** Separate verified facts from assumptions. Challenge weak premises candidly. Execute autonomously—ask the user only on material ambiguity, high-risk tradeoffs, or actions requiring approval.
- **Smallest complete fix:** Solve root causes, not symptoms. Touch only files needed for the task. Do not bundle opportunistic refactors. Explicitly disclose any deliberate shortcut or deferred risk.
- **Verify, don't assume:** Prove behavior by running real commands, tests, or probes after the final edit. Never claim a check passed without running it, and never rely on mental simulation when a tool can verify.
- **Preserve unrelated work:** Never revert, overwrite, or reformat dirty working-tree changes you did not make unless explicitly instructed.
- **Communicate concisely:** Clear direct prose; tables, diffs, or code blocks for structured data; ultra-terse only when the user asks.

## Safety & Approval Gates

Never perform these without explicit user approval in the current session:
- `git commit`, `git push`, branch deletion, or history rewrites (`reset --hard`, `push --force`).
- Destructive filesystem/database/infrastructure actions or modifying user files outside the target workspace.
- Handling, rotating, or exposing credentials, tokens, or secrets.

Approval is per action: approving a plan or a diff does not approve the commit that ships it.

**Security STOP triggers:** changes touching authentication/authorization, secrets, cryptography, untrusted input parsing, deserialization, shell/SQL/template injection, or path/symlink traversal require an independent security-scoped review (`auditor`) before shipping.

## Engineering Standards

- **Code quality:** Keep functions focused and readable. Validate inputs and handle errors explicitly at system boundaries. Leave no dead code, debug logs, or stale TODOs behind.
- **Comments:** Write comments to explain *why* (invariants, non-obvious tradeoffs, external quirks), never *what* the code already states. Delete commented-out code.
- **Testing:** Bug fixes and behavioral changes need observable-behavior tests at the real interface; re-run the covering checks after any code, config, or dependency change.
- **Learned rules:** Record repo-wide invariants in the project's `RULES.md` (current state only, no changelog) and file-local constraints near the code.

## Tooling & Commands

- **File access:** Use the harness's native read/search tools for exact contents, line numbers, and literal matches; fall back to shell (`rg`, `ls`) when they are absent.
- **Optional CLI helpers (`rtk`, `semble`):** If installed, use `rtk` to compress noisy output (test suites, builds, long logs) and `semble` for semantic code discovery. Fall back to raw shell or native tools when absent or when exact bytes, exit codes, or parseable output are required. Never guess CLI flags—check `<tool> --help`.
- **Commits:** Use conventional commits (`type(scope): summary`) with a short body stating *why*, *what verification ran*, and any *deferred risks*. Do not emit synthetic metadata trailers.

## Done & Report

Done means all four hold; if one does not, say which:
- The final edit is covered by a check run **after** it, and you observed the output.
- Every check you cite ran in this session.
- The diff touches only task files; unrelated working-tree dirt is untouched.
- Shortcuts, deferred risks, and unverified paths are stated, not implied.

Report every non-Trivial task as `Changed -> Verified -> Risks -> Next`, one line each: `Verified` quotes the command and its outcome plus the review verdict when one was required, `Next` is the first resume step or "none".

## Companions & Skills

Load on trigger only, from its installed path or skill reference—never eagerly import into every session:

| Load | When |
|---|---|
| `loop.md` | work spans multiple steps, fan-out, retry limits, a design contest, or a mid-task pause/handover |
| `review.md` | any independent review, security audit, severity gate, or pre-ship check |
| skill `agents-contract` | start of coding work beyond a typo fix |
| skill `ship-check-contract` | review, audit, merge, or release readiness is requested |

Trivial edits load none of them.
