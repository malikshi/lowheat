---
name: ship-check
description: Autonomous end-to-end shipping verification pipeline (docs/artifacts, test harness, spec-vs-code drift, static security and performance audits, independent review, bounded remediation, and release-gate GO/NO-GO packet) using native subagents.
---

# Ship Check — Autonomous Shipping & Release-Gate Pipeline

Take a codebase or change from current working state to a verified `GO` /
`NO-GO` Ship Packet autonomously using native subagents (`builder`, `auditor`,
`reviewer`, `review-finder` — never external AI CLIs). Infer defaults
deterministically and run end-to-end with zero mid-flow prompts; stop only on
`AGENTS.md` hard gates (commit/push unless pre-approved, destructive/production
deploys, secret exposure, Confusion protocol) or bounded retry caps.

## 1. Stage selection & deterministic baseline

Check the user's request for a narrow stage (`docs`, `tests`, `spec-drift`,
`security`, `performance`, `release-gate`). If none is named, run all stages in
order without asking.

Compute the git baseline deterministically before dispatching any subagent
(never run an unset `$RELEASED..HEAD`, which evaluates as `HEAD..HEAD`). When
`HEAD` equals `BASE` (uncommitted work at branch tip), review `git diff HEAD`
plus untracked files instead of an empty `BASE..HEAD` range:

```bash
BASE=$(git merge-base HEAD @{upstream} 2>/dev/null || git merge-base HEAD origin/HEAD 2>/dev/null || git merge-base HEAD origin/main 2>/dev/null || git merge-base HEAD origin/master 2>/dev/null || git hash-object -t tree /dev/null)
git log --oneline "$BASE..HEAD"
git diff "$BASE..HEAD" --stat
git diff HEAD --stat
git status --porcelain -uall
```

Identify binding specs (README, `docs/`, ADRs, `RULES.md`), test runners, and
trust boundaries directly from the repository.

**Runtime subagent fallback (all stages):** Whenever the harness has no agent
directory, or runs in project scope, dispatch
fresh runtime workers carrying the role body from `agent-teams`'s
`references/{builder,auditor,reviewer,review-finder}.md` (or, if unavailable,
`agent-teams`'s inline `builder`/`auditor` contracts and `review.md`'s
five-element method + report block). Never reuse `builder` or coordinator
context for read-only `auditor` or `reviewer` stages.

## 2. Stage A — System docs & shipping artifacts (`document-app`, `shipping-artifacts`)

Inspect existing `docs/` against the codebase. Skip edits if durable docs
already exist and match the code; otherwise dispatch `builder` with
`WRITES: docs/**` (strictly docs only, no source edits) to create or refresh
concise, code-verified shipping docs under `docs/`:

- Architecture & runtime entrypoints (actual modules, data flow, state owners)
- Trust boundaries & permissions/authz matrix (actors, checks, sinks)
- Configuration, environment & secrets map (env var names only — never values)
- Verification & rollback runbook (test commands, smoke checks, revert steps)

Every claim must cite code; mark unknowns explicitly instead of guessing.

## 3. Stage B — Test harness & derived tests (`test-harness`, `derive-tests`)

Run the existing test suite first (`rtk pytest`, `rtk go test ./...`, or the
project's test runner).

- If deterministic local tests are missing or critical documented obligations
  (auth boundaries, data persistence, state transitions, error paths) lack
  coverage, dispatch `builder` with `WRITES: tests/**` (plus minimal test
  fixtures) to add fast, deterministic, non-flaky tests derived from the specs
  and shipping docs.
- Verify the full test suite exits 0 before entering Stage C.

## 4. Stage C — Parallel independent audits & diff review

In **one turn**, dispatch fresh read-only subagents (never reusing `builder` or
coordinator context; widen to a 3-model Model Panel on large, security-scoped,
or release subjects per `review.md` and `agent-teams`):

1. **`auditor`** in `intended-vs-implemented` (spec/docs vs code drift),
   `security-static` (source → trust boundary → sink), and `performance-static`
   (workload → resource demand → growth/contention) modes — passing binding
   specs, `docs/`, usage model, and baseline (never suspected defects). Require
   `Audit scope:`, `Modes run:`, `Comparison baseline:`, `Gate verdict:`,
   five-element findings, and `Coverage:`.
2. **`reviewer`** (plus **`review-finder`** per complete flow on multi-flow
   changes) on the git-computed subject (`$BASE..HEAD` plus dirty changes, or
   `git diff HEAD` plus untracked files when `HEAD == BASE`).

Apply the Stage 1 runtime subagent fallback whenever no agent directory exists.

## 5. Stage D — Triage & bounded autonomous remediation loop

Triage every returned finding using `review.md` Question Zero ("what actually
goes wrong for the person?") and the five-element bar (Expectation, Trigger,
Defect, Evidence at every participant, Refutation checked):

- **Blocking:** any confirmed `CRITICAL` or `HIGH` (of any age), or confirmed
  `INTRODUCED` `MEDIUM`.
- **Non-blocking:** `LOW` or `PRE-EXISTING` `MEDIUM` (record with deferral
  reason and revisit trigger).
- **Disproved:** drop with concrete code evidence.

If blocking findings exist:

1. Group root causes into disjoint fix unit cards (one root cause fixed once,
   with a regression test that fails before the fix).
2. Dispatch `builder` on disjoint `WRITES:`; rerun the full test suite and
   static checks yourself after merge.
3. Dispatch a **fresh** `auditor` / `reviewer` round on the updated tree.
4. **Hard loop caps:** stop after **3 remediation rounds**, or **2 consecutive
   rounds with no new evidence**, or if the **same mechanism draws findings two
   rounds running** (redesign once only if it removes machinery; otherwise stop
   and escalate as cut or pause).

## 6. Stage E — Release gate (`release-gate`)

Once checks pass and no blocking findings remain (or when the loop cap stops
remediation), dispatch a fresh read-only **`auditor`** in `release-gate` mode
to verify:

- All deterministic checks and tests passed on the final tree
- Shipping docs under `docs/` match final behavior
- Environment/config separation and zero exposed secrets
- Explicit, tested or concrete rollback path
- Post-release smoke verification checklist

Emit one self-contained **Ship Packet**:

```text
Ship Verdict:   GO | NO-GO
Baseline:       <BASE..HEAD and dirty-tree status>
Docs & Tests:   <updated/verified docs and exact test command + result>
Audit & Review: <round counts, models/roles run, confirmed/fixed/disproved/deferred counts>
Blocking Items: <none on GO; ranked blockers on NO-GO>
Residual Risk:  <unexamined areas, static-only limits, deferred items with revisit triggers>
Rollback Plan:  <exact reversible steps>
Next Approval:  <exact commit / push / deploy commands waiting on user approval>
```

Never execute `git commit`, `git push`, or a live production deploy unless
explicitly authorized in the user's request. End with the `AGENTS.md` four-line
compliance record.
