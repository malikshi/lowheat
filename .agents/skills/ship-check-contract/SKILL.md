---
name: ship-check-contract
description: Use when preparing a branch, release, or deliverable for merge or publication, auditing spec-vs-implementation drift, static security, or performance, or producing a GO/NO-GO ship packet.
license: MIT
metadata:
  author: malikshi
  version: "1.0.0"
---

# Ship Check — Autonomous Readiness & Release-Gate Pipeline

Drive a branch, repository, or structured deliverable to an evidence-backed
`GO` / `NO-GO` **Ship Packet** using native subagents (`builder`, `auditor`,
`reviewer`, `review-finder`) and `references/review.md`. Run end-to-end with
zero mid-flow prompts; pause only on hard gates (commit/push unless
pre-approved, destructive/production deploys, secret exposure, Confusion
protocol) or bounded remediation caps.

## 1. Stage routing matrix & deterministic baseline

Inspect the request for a narrow stage; if omitted, run **all stages (`A → E`)
in order** without asking:

| Requested scope | Stages run | Role & access | Permitted mutations |
|---|---|---|---|
| `docs` | Stage A | `builder` (`workspace-write`) | `WRITES: docs/**` (or deliverable docs) only; skip if accurate |
| `tests` | Stage B | `builder` (`workspace-write`) | `WRITES: tests/**` + test fixtures only |
| `spec-drift`, `security`, or `performance` | Stage C (selected mode) | `auditor` (`read-only`) | **None** — strictly read-only |
| `release-gate` | Stage C + Stage E | `auditor` + `reviewer` (`read-only`) | **None** — strictly read-only |
| Omitted / `all` / full ship check | Stages A → B → C → D → E | `builder` + `auditor` + `reviewer` | `docs/**`, `tests/**`, and Stage D fix `WRITES:` |

Read-only scopes (`spec-drift`, `security`, `performance`, `release-gate`)
**never** dispatch `builder` or mutate tracked files.

Compute the git baseline deterministically before dispatch (never an unset
`$RELEASED..HEAD`, which git parses as empty `HEAD..HEAD`). When `HEAD` equals
`BASE`, review `git diff HEAD` plus untracked files. For non-git deliverables,
list exact artifact and spec paths instead.

```bash
BASE=$(git merge-base HEAD '@{upstream}' 2>/dev/null || git merge-base HEAD origin/HEAD 2>/dev/null || git merge-base HEAD origin/main 2>/dev/null || git merge-base HEAD origin/master 2>/dev/null || git hash-object -t tree /dev/null)
git log --oneline "$BASE..HEAD"
git diff "$BASE..HEAD" --stat
git diff HEAD --stat
git status --porcelain -uall
```

Locate binding specs (README, `docs/`, ADRs, `RULES.md`, or brief), test
runners, and trust boundaries. Dispatch installed canonical agents or fresh
runtime workers prepending this skill's bundled references
(`references/builder.md`, `references/auditor.md`, `references/reviewer.md`,
`references/review-finder.md`). Enforce a strict context firewall: never pass
`builder` reasoning, suspected defects, or approval prompts to read-only roles.

## 2. Stage A — System docs & deliverable artifacts

Compare `docs/` (or deliverable docs) against actual code or source facts. Skip
edits when durable docs already match; otherwise dispatch `builder`
(`workspace-write`, `WRITES: docs/**`) to write concise, cited docs covering:

- Architecture, runtime entrypoints, data flow, and state owners (or deliverable
  structure and source map)
- Trust boundaries and permissions/authz matrix (actors, checks, sinks)
- Configuration, env, and secrets map (var names only — never values)
- Verification and rollback runbook (exact commands, smoke checks, revert steps)

Mark unknowns explicitly; never invent behavior. Verify `WRITES:` stayed inside
assigned doc paths.

## 3. Stage B — Verification suite & derived tests

Run existing deterministic checks first (`rtk pytest`, `rtk go test ./...`,
project runner, or schema/link/fact checks for general deliverables). If
critical documented obligations (authz, persistence, state transitions, boundary
errors) lack local coverage, dispatch `builder` (`workspace-write`,
`WRITES: tests/**`) for fast, non-flaky tests derived from specs and `docs/`.
Confirm all checks exit `0` before Stage C.

## 4. Stage C — Parallel independent audits & review

In **one turn**, dispatch fresh read-only subagents (widening to a 3-model Model
Panel on large, security-scoped, or release subjects per `references/review.md`):

1. **`auditor` (`read-only`)** in `intended-vs-implemented`, `security-static`,
   and `performance-static` modes (or requested mode; for general deliverables,
   `intended-vs-implemented` checks claims against sources), with specs, `docs/`,
   usage model, and `BASE`.
2. **`reviewer` (`read-only`)** — plus **`review-finder`** per complete flow or
   section on multi-flow subjects — over `$BASE..HEAD` and working-tree changes
   (or full deliverable set).

Require `Read-only controls:`, five-element `[INTRODUCED|PRE-EXISTING]`
findings, and `Coverage:` from every read-only worker.

## 5. Stage D — Triage & bounded remediation

Triage every finding via `references/review.md` Question Zero and five elements:

- **Blocking:** confirmed `CRITICAL`/`HIGH` (any age) or `INTRODUCED` `MEDIUM`.
- **Non-blocking:** `LOW` or `PRE-EXISTING` `MEDIUM` (record deferral reason +
  revisit trigger).
- **Disproved:** drop with `file:line` or source evidence.

When blocking findings exist in full-pipeline mode:
1. Group root causes into disjoint `builder` fix units (failing-first regression
   test + CodeDNA maintenance for code).
2. Verify `WRITES:` boundaries and rerun full checks after merge.
3. Dispatch a **fresh** `auditor` / `reviewer` round on the updated tree.
4. **Loop caps:** stop after **3 remediation rounds**, **2 rounds with no new
   evidence**, or **2 consecutive rounds faulting the same mechanism** (redesign
   once only if removing machinery; else pause and emit a handover packet).

## 6. Stage E — Release gate & Ship Packet

Dispatch a fresh read-only **`auditor`** in `release-gate` mode to verify green
checks, accurate docs/deliverables, clean env/secrets separation, concrete
rollback steps, zero blockers, and smoke checks. Emit one **Ship Packet**:

```text
Ship Verdict:   GO | NO-GO
Baseline:       <BASE..HEAD and dirty-tree status, or artifact paths>
Docs & Tests:   <verified docs/deliverables and exact check + exit status>
Audit & Review: <rounds, roles/models, read-only controls, confirmed/fixed/disproved/deferred>
Blocking Items: <none on GO; ranked blockers on NO-GO>
Residual Risk:  <unexamined areas, static limits, deferred items + triggers>
Rollback Plan:  <exact reversible steps>
Next Approval:  <exact commit / push / deploy / publish commands waiting on user>
```

Never run `git commit`, `git push`, or live deploys/publications without
explicit user approval. End with the four-line Compliance record (`Size`,
`Skill`, `Commands`, `Review`).
