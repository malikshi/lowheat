---
name: ship-check
description: Use when preparing a branch or repository for merge or release, auditing spec-vs-implementation drift, static security, or performance, or producing a GO/NO-GO ship packet.
---

# Ship Check — Autonomous Shipping & Release-Gate Pipeline

Drive a branch or repository from working state to an evidence-backed `GO` /
`NO-GO` **Ship Packet** using native subagents (`builder`, `auditor`,
`reviewer`, `review-finder`) orchestrated per `agent-teams` and `review.md`. Run
end-to-end with zero mid-flow prompts; pause only on `AGENTS.md` hard gates
(commit/push unless pre-approved, destructive/production deploys, secret
exposure, Confusion protocol) or bounded remediation caps.

## 1. Stage routing matrix & deterministic baseline

Inspect the user's request for a named narrow stage; if none is named, run **all
stages (`A → E`) in order** without asking:

| Requested scope | Stages run | Role & access | Permitted mutations |
|---|---|---|---|
| `docs` | Stage A | `builder` (`workspace-write`) | `WRITES: docs/**` only (skip if accurate) |
| `tests` | Stage B | `builder` (`workspace-write`) | `WRITES: tests/**` + test fixtures only |
| `spec-drift`, `security`, or `performance` | Stage C (selected mode) | `auditor` (`read-only`) | **None** — strictly read-only |
| `release-gate` | Stage C + Stage E | `auditor` + `reviewer` (`read-only`) | **None** — strictly read-only |
| Omitted / `all` / full ship check | Stages A → B → C → D → E | `builder` + `auditor` + `reviewer` | `docs/**`, `tests/**`, and Stage D fix `WRITES:` |

Requesting a read-only stage (`spec-drift`, `security`, `performance`,
`release-gate`) **never** dispatches `builder` or modifies tracked files.

Compute the git baseline deterministically before any dispatch (never run an
unset `$RELEASED..HEAD`, which git parses as empty `HEAD..HEAD`). When `HEAD`
equals `BASE`, review `git diff HEAD` plus untracked files:

```bash
BASE=$(git merge-base HEAD '@{upstream}' 2>/dev/null || git merge-base HEAD origin/HEAD 2>/dev/null || git merge-base HEAD origin/main 2>/dev/null || git merge-base HEAD origin/master 2>/dev/null || git hash-object -t tree /dev/null)
git log --oneline "$BASE..HEAD"
git diff "$BASE..HEAD" --stat
git diff HEAD --stat
git status --porcelain -uall
```

Locate binding specs (README, `docs/`, ADRs, `RULES.md`), test runners, and
trust boundaries from the repo. Dispatch subagents along `agent-teams`'s native
dispatch ladder (installed agent → fresh runtime worker carrying `agent-teams`'s
`references/{builder,auditor,reviewer,review-finder}.md` or inline contracts),
enforcing `agent-teams`'s **context firewall** between `builder` and read-only
verifiers.

## 2. Stage A — System docs & shipping artifacts

Compare `docs/` against actual code. Skip edits when durable docs exist and
match implementation; otherwise dispatch `builder` (`workspace-write`,
`WRITES: docs/**`) to create or update concise, code-cited shipping docs:

- Architecture, runtime entrypoints, data flow, and state owners
- Trust boundaries and permissions/authz matrix (actors, checks, sinks)
- Configuration, environment, and secrets map (var names only — never values)
- Verification and rollback runbook (exact commands, smoke checks, revert steps)

Mark unknowns explicitly; never invent behavior. Verify `WRITES:` stayed inside
`docs/**`.

## 3. Stage B — Test harness & derived tests

Run existing deterministic checks first (`rtk pytest`, `rtk go test ./...`, or
project runner). If critical documented obligations (authz, persistence, state
transitions, boundary errors) lack deterministic local coverage, dispatch
`builder` (`workspace-write`, `WRITES: tests/**`) to add fast, non-flaky tests
derived from specs and `docs/`. Confirm the full suite exits `0` before Stage C.

## 4. Stage C — Parallel independent audits & diff review

In **one turn**, dispatch fresh read-only subagents (widening to a 3-model Model
Panel on large, security-scoped, or release subjects per `review.md` and
`agent-teams`):

1. **`auditor` (`read-only`)** in `intended-vs-implemented`, `security-static`,
   and `performance-static` modes (or the single requested mode), supplying
   binding specs, `docs/`, usage model, and `BASE`.
2. **`reviewer` (`read-only`)** — plus **`review-finder`** per complete flow on
   multi-flow diffs — over `$BASE..HEAD` and working-tree changes.

Require `Read-only controls:`, five-element `[INTRODUCED|PRE-EXISTING]`
findings, and `Coverage:` from every read-only worker.

## 5. Stage D — Triage & bounded autonomous remediation

Triage every finding via `review.md` Question Zero and the five-element bar:

- **Blocking:** confirmed `CRITICAL` or `HIGH` (any age), or confirmed
  `INTRODUCED` `MEDIUM`.
- **Non-blocking:** `LOW` or `PRE-EXISTING` `MEDIUM` (record deferral reason +
  revisit trigger).
- **Disproved:** drop with `file:line` code evidence.

When blocking findings exist in full-pipeline mode:
1. Group root causes into disjoint `builder` fix unit cards, each requiring a
   regression test that fails before the fix, plus CodeDNA maintenance.
2. Verify `WRITES:` boundaries and rerun the full test/check suite after merge.
3. Dispatch a **fresh** `auditor` / `reviewer` round on the updated tree.
4. **Loop caps:** stop after **3 remediation rounds**, **2 rounds with no new
   evidence**, or **2 consecutive rounds faulting the same mechanism** (redesign
   once only if removing machinery; else escalate as cut/pause and emit a
   `session-continuity` handover).

## 6. Stage E — Release gate & Ship Packet

Dispatch a fresh read-only **`auditor`** in `release-gate` mode to verify green
checks, accurate `docs/`, clean env/secrets separation, concrete rollback steps,
zero unresolved blockers, and post-release smoke checks. Emit one **Ship
Packet**:

```text
Ship Verdict:   GO | NO-GO
Baseline:       <BASE..HEAD and dirty-tree status>
Docs & Tests:   <verified docs and exact test command + exit status>
Audit & Review: <rounds, models/roles, read-only controls, confirmed/fixed/disproved/deferred>
Blocking Items: <none on GO; ranked blockers on NO-GO>
Residual Risk:  <unexamined areas, static limits, deferred items with revisit triggers>
Rollback Plan:  <exact reversible steps>
Next Approval:  <exact commit / push / deploy commands waiting on user approval>
```

Never run `git commit`, `git push`, or live deploys without explicit user
approval. End with the `AGENTS.md` four-line compliance record.
