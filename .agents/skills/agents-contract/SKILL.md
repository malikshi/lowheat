---
name: agents-contract
description: MANDATORY session bootstrap for the cross-agent operating contract (engineering and general work). Use before any task tool call at session start, or whenever AGENTS.md is not preloaded in context.
license: MIT
metadata:
  author: malikshi
  version: "1.0.0"
---

# Agents Contract — Bootstrap & Orchestration Router

If `AGENTS.md` is not preloaded, read `references/contract.md` first; else route
directly to the needed `references/*.md` file or sibling skill
(`agent-teams-contract`, `ship-check-contract`, `session-continuity-contract`).

## 0. Startup gate (before any task tool call)

- **Trivial lane:** Direct Q&A, explanation, brainstorm, or short copy (no edits
  or shell commands) → answer directly; skip bootstrap and Compliance record.
- **All other tasks:**
  1. **Load this skill** (or read `.agents/skills/agents-contract/SKILL.md`;
     else state `skill unavailable` and follow `AGENTS.md` /
     `references/contract.md`).
  2. **State task size** (`trivial`, `small`, `medium`, or `large`) and
     **command lane** (RTK-wrapped default; `none` if no commands run; raw only
     for exact bytes, parseable output, streaming, or secrets, stating why).
     Do not end Turn 1 after stating these — proceed into the Work Loop.

## 1. Sizing & orchestration router

| Trigger | Scope (engineering & general) | Dispatch |
|---|---|---|
| `trivial` | Q&A, explanation, brainstorm, short copy | Direct answer (no ceremony) |
| `small` | 1–2 file mechanical edit or quick lookup | Solo inline; diff/grep check; self-review |
| `medium` | Localized fix/feature, spec, brief, analysis | Solo inline (TDD + regression test or rubric check); `reviewer` if gated |
| `large` / ≥2 disjoint `WRITES:` | Cross-module/architecture/UX or multi-track work | `references/loop.md` + `agent-teams-contract` → `builder`; `reviewer`/`auditor` or Model panel |
| Multi-flow review / audit | Multi-flow diff, spec, or deliverable critique | `references/review.md` + `agent-teams-contract` → `review-finder` + `reviewer` |
| Pre-merge / release / ship | Docs, derived tests, audits, `GO`/`NO-GO` packet | `ship-check-contract` → `builder`, `auditor`, `reviewer` |
| Pause / resume / retro | Multi-unit state, handover, step-7 lessons | `session-continuity-contract` (no repo ledger) |

## 2. Work Loop (`references/loop.md`)

1. **Define check:** problem, *why*, and pass criteria (exit code, diff, schema, or rubric).
2. **Read first:** locate via `references/semble.md`; read touched files, CodeDNA headers, tests, or sources.
3. **Plan units:** cut `UNIT`/`WRITES:` cards; parallelize only disjoint write sets via `agent-teams-contract`.
4. **Implement & verify:** edit inside `WRITES:` (TDD for code), run check, keep/revert own edits (3-try cap).
5. **Merge & review:** verify `WRITES:` + merged checks; self-review; gated work gets fresh independent review (`references/review.md`).
6. **Prove & gate by undo cost:** cheap → keep; reversible/wide → evidence + rollback; irreversible → stop for approval (`ship-check-contract` on releases). Passing checks never authorize commit/push.
7. **Report & retro:** stop on green check, 3-remediation cap, 2 rounds without new evidence, >80% context, or budget cap; land tracked-file retro edits before final review (or re-run checks/review/Stage E when applicable) and run `session-continuity-contract`. Fix root causes; never work around.

## 3. Core gates

- **Precedence:** Harness system/safety → user request → then the project's `RULES.md` (narrows contract, never relaxes the approval gates) → `AGENTS.md` / `references/contract.md` → mirrors.
- **Autonomy & scope (`references/ponytail.md`):** Execute end-to-end without pausing unless asked; pick the smallest reversible convention-matching option, verify, and disclose skipped scope/risk. Stop under Confusion protocol only when evidence cannot resolve ambiguity AND a wrong choice risks data loss, security, production impact, or external contracts.
- **Voice:** Concise plain prose by default (answer first; verbatim paths, numbers, negations). Load `references/caveman.md` only when opted in.
- **RTK gate & discovery (`references/commands.md`, `references/semble.md`):** Semble MCP → Semble subagent/CLI → `rtk grep` → native Grep/Glob; read natively. Try `rtk <cmd>` first when skimming; run raw only with a stated fidelity reason. Never chain `cd <path> && <command>`.
- **Hard gates:** Never commit, push, expose secrets, bypass hooks, or run destructive/irreversible/production actions without explicit approval and rollback. Wait for spawned subagents before ending a turn.

## 4. Engineering, CodeDNA & security (code tasks)

- **DoD:** Idiomatic names; functions <50 lines, files ≤800 lines, nesting <4; boundary validation/errors; immutable shared state; no secrets/debug/dead code; deterministic TDD tests (80% floor).
- **CodeDNA (`references/codedna.md`):** Commented source only (never `.md`/`.json`/`.txt`). Keep L1 header, L2 `Rules:` on non-trivial public fns, inline `# Rules:`/`# message:` on non-obvious invariants; drop non-CodeDNA comments on edited blocks; run `scripts/codedna_check.py`.
- **Comment audit** (earlier label wins): Tautology (delete), Excuse (delete + `docs/comment-debt.md`), Stale (delete), Decision Record (delete + `docs/adr/` in same change).
- **Security & STOP triggers:** Parameterized SQL, sanitized HTML, authn/authz, CSRF, rate limits, non-leaking errors. Independent security-scoped review required on auth, untrusted input, DB queries, path-dynamic/privileged file ops, external APIs, crypto, or payments (CRITICAL/HIGH any age and INTRODUCED MEDIUM block commit).

## 5. Review & Model panel (`references/review.md`)

- **Self-review:** Check boundary agreements; fix CRITICAL/HIGH first. Promote only five-element refuted findings (Expectation, Trigger, Defect, Impact, counterargument checked). Zero findings ≠ "bug-free".
- **Independent review (`review.md`):** Mandatory on shared branches, merges, STOP triggers, and releases. Dispatch installed `reviewer` (+ `review-finder` per flow) → fresh runtime read-only subagent with `references/review.md` → `RULES.md` recorded fallback → fresh builder-family subagent → inline five-element + STOP-trigger audit (`Review: unavailable (...)`). Never share builder context; report `Read-only controls:` and have the coordinator confirm an unchanged worktree; compute git `BASE` deterministically; re-run after fixes until no INTRODUCED finding above Low and no CRITICAL/HIGH of any age. The author/coordinator triages findings and records verdict, scope, rounds, outcomes, and open risk.
- **Model panel:** On large, security-scoped, or release subjects, dispatch the `reviewer`, `review-finder`, or `auditor` body plus byte-identical brief across three isolated models in one turn (never pin `model`). One panel = one round; judge lone findings by five elements, never votes.

## 6. Commits & Compliance record

- **Commits:** `<type>(<scope>): <description>` (the scope is optional). With explicit approval only, append trailers in the final paragraph:

```text
AI-Agent:    <model-id | unknown>
AI-Provider: <provider | unknown>
AI-Session:  <session_id | unknown>
AI-Visited:  <files read>
AI-Verified: <commands and result>
AI-Rejected: <reverted attempts, or none>
AI-Message:  <one-line outcome or open risk>
```

- **Compliance record** (end of every non-trivial final report):

```text
Size: trivial | small | medium | large
Skill: agents-contract loaded | SKILL.md fallback | unavailable (reason)
Commands: RTK-wrapped N, raw M (reasons) | none | RTK unavailable
Review: independent verdict | not required (small or local, no STOP trigger) | unavailable (reason)
```

## 7. Bundled references & sibling skills

- `references/contract.md` (full core), `references/codedna.md` + `scripts/codedna_check.py` (CodeDNA/audit), `references/commands.md` (RTK), `references/semble.md` (discovery), `references/caveman.md` (opt-in voice), `references/ponytail.md` (scope ladder), `references/loop.md` (units/retries/undo), `references/review.md` (agreements/refutation/panel).
- Sibling skills: `agent-teams-contract`, `ship-check-contract`, `session-continuity-contract`.
