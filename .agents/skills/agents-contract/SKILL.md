---
name: agents-contract
description: MANDATORY session bootstrap under the repository's AGENTS.md operating contract. Use before any task tool call at task start, or when AGENTS.md is not preloaded in context.
---

# Agents Contract — Execution & Orchestration Router

If `AGENTS.md` is not already loaded in session context, read
`references/contract.md` first (byte-identical to `AGENTS.md`). Load
`references/codedna.md` when editing commented source and
`references/commands.md` for the RTK CLI catalogue; sibling companions
(`caveman.md`, `ponytail.md`, `semble.md`, `loop.md`, `review.md`) sit beside
`AGENTS.md`.

## 0. Startup gate (before any task tool call)

1. **Load this skill** (or read tracked `.agents/skills/agents-contract/SKILL.md`;
   else state `skill unavailable` and follow `AGENTS.md`).
2. **State task size** (`small`, `medium`, or `large`) and **command lane**
   (RTK-wrapped default; raw only for exact bytes, parseable output, streaming,
   or secrets, stating why). Do not end Turn 1 after stating these — proceed
   directly into the Work Loop.

## 1. Orchestration router

| Trigger / phase | Load / dispatch | Rule |
|---|---|---|
| `small` (1–2 file mechanical edit) | Solo inline | Zero subagents; diff/grep check; self-review |
| `medium` (single-module behavior/fix) | Solo inline + TDD; `reviewer` if gated | Module + regression test; independent `reviewer` on STOP triggers, shared branches, merges, or releases |
| `large` or ≥2 disjoint write sets | `loop.md` + `agent-teams` → `builder` | Disjoint `WRITES:` unit cards; mechanical diff gate; full suites; `reviewer` / `auditor` or Model panel |
| Multi-flow diff review | `review.md` + `agent-teams` → `review-finder` | One `review-finder` per complete flow + `reviewer` ship verdict |
| Pre-merge / release readiness | `ship-check` → `builder`, `auditor`, `reviewer` | Docs, derived tests, static audits, bounded remediation, `GO`/`NO-GO` Ship Packet |
| Multi-unit tracking, pause/cap, or step-7 retro | `session-continuity` | Native todo/scratch only (no repo ledger); verified git resume/handover; lessons to `RULES.md` / CodeDNA |

## 2. Work Loop

Each step ends with a program-verifiable gate (`loop.md`):

1. **Define the check.** State problem, *why*, and runnable pass criteria (exit
   code, schema, diff boundary, or eval threshold).
2. **Read first.** Locate via `semble.md`; read touched files, CodeDNA headers,
   and tests before editing.
3. **Plan smallest unit graph.** One job, input, output, check, failure, and
   `WRITES:` per unit (`loop.md`); fan out only disjoint write sets via
   `agent-teams`.
4. **Implement with TDD.** Edit inside `WRITES:` (inline or `builder`), run fixed
   check, keep or revert your own edits. Cap behavior units at 3 hypotheses.
5. **Merge, then review.** Verify `WRITES:` boundaries and merged checks; failed
   or blocked units return `UNIT`, `VERDICT` (`FAIL | BLOCKED`), `REASON`,
   `EVIDENCE`, `SCOPE`. Self-review against Definition of Done; shared branches,
   merges, releases, and STOP triggers get fresh independent review (`review.md`).
6. **Prove & gate by undo cost.** Cheap/contained → keep; reversible/wide →
   evidence + rollback path; irreversible → stop for explicit approval (run
   `ship-check` on release scope). Passing checks never authorize commit/push.
7. **Report, learn, record.** Stop on passing check, 2 rounds without new
   evidence, or budget cap. Report `Changed`/`Checked`/`Rejected`/`Approval`/
   `Unverified`; route durable invariants via `session-continuity` into CodeDNA
   `rules:`, project `RULES.md`, or upstream contract.

Fix root causes on failure; never work around or declare done.

## 3. Decision & command gates

- **Precedence:** Harness system prompt and safety rules, then user's current
  request, then the project's `RULES.md` (narrows the contract and never relaxes the approval gates), then `AGENTS.md` on disk, then skill summaries/mirrors.
  Refresh stale `Contract-Version` copies before acting.
- **Autonomy:** Execute end-to-end without pausing for plan/step confirmations
  unless asked. Pick the smallest convention-matching reversible option, verify,
  and disclose assumptions + skipped scope/residual risk (`ponytail.md`).
- **Confusion protocol:** Stop, present 2–3 options with trade-offs, and ask
  **only** when codebase evidence cannot settle ambiguity AND a wrong choice
  risks destructive actions, data loss, security exposure, production impact, or
  breaking an external contract.
- **Discovery ladder:** Semble MCP (`search`/`find_related`) → Semble CLI →
  `rtk grep` (lossy survey) → native Grep/Glob (exact `line:content`); read
  files natively (`rtk read` equals `cat`).
- **RTK gate:** Attempt `rtk <cmd>` first when skimming (`rtk git status`,
  `rtk pytest -q`); run raw only with a stated fidelity reason. If RTK hides
  needed output, use `rtk recall <hash>` or rerun raw once and stop wrapping
  that command. Never chain `cd <path> && <command>`.
- **Hard gates:** Never commit, push, expose secrets, bypass hooks, or run
  destructive/irreversible/production commands without explicit user approval
  and a rollback plan. Wait for all spawned subagents before ending a turn.

## 4. Engineering, CodeDNA & security gates

- **Definition of Done:** Readable idiomatic names, no magic numbers; functions
  <50 lines, files ≤800 lines, nesting <4; explicit boundary validation and
  error handling; immutable shared state; no secrets, debug, or dead code; TDD +
  AAA tests meeting project coverage floor (80% default); smallest proven diff.
- **CodeDNA (`references/codedna.md`):** Apply to commented source files only
  (never `.md`, `.json`, `.txt`, `.rst`, `.tex`). Maintain L1 (`filename —
  description` ≤15 words, `exports:`, `used_by:`, optional `related:`, `rules:`,
  ≤5 `agent:` lines + optional `message:`), L2 `Rules:` on non-trivial public
  functions, and inline `# Rules:` / `# message:` on non-obvious invariants.
  Delete non-CodeDNA comments on edited blocks and run `scripts/codedna_check.py`
  when present.
- **Comment audit:** Grade every comment (earlier label wins): Tautology
  (delete), Excuse (delete + row in `docs/comment-debt.md`), Stale (delete),
  Decision Record (delete + `docs/adr/NNNN-slug.md` in the same change).
- **Security & STOP triggers:** Parameterized SQL, sanitized HTML, CSRF,
  authn/authz, rate limits, non-leaking errors. **STOP triggers** require
  independent security-scoped review on auth, untrusted input, DB queries,
  path-dynamic/privileged file ops, external APIs, crypto, or payments.
  CRITICAL or HIGH blocks commit.

## 5. Code review & Model panel (`review.md`)

- **Self-review:** Check cross-boundary agreements and fix CRITICAL/HIGH first.
  Every promoted finding requires five-element refutation: Expectation, feasible
  Trigger, Defect at every participant, observable Impact, and strongest
  counterargument checked. Zero supported findings is valid — never claim
  "bug-free".
- **Independent review:** Non-author verdict, mandatory on shared branches,
  merges, STOP triggers, and releases. Dispatch ladder: installed `reviewer` (+
  `review-finder` per flow on multi-flow diffs) → fresh runtime read-only
  subagent carrying `review.md`'s method + brief → `RULES.md` recorded fallback →
  fresh builder-family subagent → inline five-element audit if zero subagent
  tools exist (`Review: unavailable (no subagent runner; inline five-element
  review completed)`). Never share builder context or suspected defects; resolve
  git `BASE` deterministically (never unset `$RELEASED..HEAD`). Re-run after
  fixes; stop at no INTRODUCED finding above Low and no CRITICAL/HIGH of any
  age. The author/coordinator triages findings and records verdict, scope, round
  count, outcomes, and open risk.
- **Model panel:** On large, security-scoped, or release subjects, dispatch the
  `reviewer`, `review-finder`, or `auditor` body plus byte-identical brief
  (from installed definitions, `agent-teams` role references, or `review.md`)
  across three isolated models in one turn using catalog IDs or distinct tool
  tiers — never pin `model` in definitions. One panel = one round; check lone
  findings by five elements, never majority vote.
- **Severity:** CRITICAL = BLOCK; HIGH = WARN; MEDIUM = INFO (fix or record
  reason, including >800-line files); LOW = NOTE.

## 6. Git workflow, verification & compliance record

- **Commits:** `<type>(<scope>): <description>`, where the scope is optional
  (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, `ci`). With
  explicit approval, append session trailers in the final paragraph (no blank
  lines inside, after any `Co-authored-by:`):

```text
AI-Agent:    <model-id | unknown>
AI-Provider: <provider | unknown>
AI-Session:  <session_id | unknown>
AI-Visited:  <files read, derived from diff and session read log>
AI-Verified: <commands run and result, one line>
AI-Rejected: <attempts tried and reverted, or none>
AI-Message:  <one-line summary of what was found or left open>
```

Verify via `git log -1 --format='%(trailers:key=AI-Agent,valueonly)'`; keep no
separate ledger.

- **Verification:** Docs/config → syntax/marker/grep; Python → `rtk pytest` (or
  raw `python3 -m pytest` / `unittest`); Go → `rtk go build ./...` +
  `rtk go vet ./...`; UI → observable behavior.
- **Compliance record** (mandatory at the end of every final report):

```text
Size:     small | medium | large
Skill:    agents-contract loaded | SKILL.md fallback | unavailable (reason)
Commands: RTK-wrapped N, raw M (reasons) | RTK unavailable
Review:   independent verdict | not required (small or local, no STOP trigger) | unavailable (reason)
```

## 7. Where to look next

- Full contract text (when `AGENTS.md` is not preloaded) → `references/contract.md`
- Full CodeDNA specification & grading examples → `references/codedna.md`
- Full RTK command & fidelity catalogue → `references/commands.md`
- Parallel subagents & Model panels → `agent-teams` skill + `loop.md`
- End-to-end release audits & Ship Packet → `ship-check` skill + `review.md`
- In-flight tracking, resume/handover, & retro → `session-continuity` skill
