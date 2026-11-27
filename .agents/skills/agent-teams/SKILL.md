---
name: agent-teams
description: Use when a task has 2+ independent units with disjoint write sets, needs isolated read-only subagent verification, or widens review or audit across a multi-model panel.
---

# Agent Teams — Autonomous Native Subagent Orchestration

Coordinate specialized subagents inside the **current harness** using its native
subagent tools. Execute end-to-end autonomously; pause only on `AGENTS.md` hard
gates (commit/push unless pre-approved, irreversible/production mutations,
secrets, Confusion protocol) or bounded retry/remediation caps.

Keep `small` (1–2 file mechanical) or tightly coupled single-file tasks **solo
in the coordinator** — never spawn subagents for ceremony.

## 1. Native dispatch ladder

Dispatch along this ladder without asking the user:

1. **Installed canonical subagent** (`builder`, `auditor`, `reviewer`,
   `review-finder`) when the harness loads an agent directory.
2. **Fresh runtime subagent** (`define_subagent` / generic worker / `research`
   for read-only roles) when the harness exposes subagent tools without an agent
   directory or runs in project scope — read the byte-identical role body from
   this skill's `references/{builder,auditor,reviewer,review-finder}.md`
   verbatim and prepend it to the brief (or use the inline fallback contracts
   below when skill references are absent).
3. **Single-session fallback** only when the harness exposes zero subagent
   tools: execute sequentially in-session, run the full verification checklist
   inline, and disclose `Review: unavailable (no subagent runner; inline
   five-element review completed)` without faking independence.

### Inline fallback contracts (project scope without skill references)

- **`builder` (`workspace-write`):** Execute one unit card (`UNIT`, `INPUT`,
  `OUTPUT`, `CHECK`, `FAILURE`, `WRITES`) with TDD and CodeDNA maintenance
  strictly inside `WRITES:`, cap at 3 hypotheses, never commit or push, and
  return `UNIT`, `VERDICT: PASS | FAIL | BLOCKED`, `REASON`, `CHANGED`,
  `CHECKED`, `REJECTED`, `EVIDENCE`, `SCOPE`, `NEXT`.
- **`auditor` (`read-only`):** Run requested/inferred modes
  (`intended-vs-implemented`, `security-static`, `performance-static`,
  `release-gate`) using five-element refutation, edit nothing, and emit
  `Audit scope:`, `Modes run:`, `Comparison baseline:`, `Read-only controls:`,
  `Gate verdict: GO | NO-GO | N/A`, `[INTRODUCED|PRE-EXISTING]` findings, and
  `Coverage:`.
- **`reviewer` (`read-only`):** Answer "what would block or break this release?"
  from the mechanical git range, specs, and usage model; edit nothing; emit
  `Review scope:`, `Comparison baseline:`, `Selected dimensions:`,
  `Read-only controls:`, five-element `[INTRODUCED|PRE-EXISTING]` findings, and
  `Coverage:`.
- **`review-finder` (`read-only`):** Trace both sides of every agreement in one
  assigned flow and dimension (`correctness`, `performance`, `security`); edit
  nothing; emit `Read-only controls:`, five-element `[INTRODUCED|PRE-EXISTING]`
  findings, and `Coverage:`.

## 2. Role ownership & context firewall

| Role | Access | Owns | Never owns |
|---|---|---|---|
| **Coordinator** | full | Problem framing, unit graph, disjoint `WRITES:`, boundary & merge checks, Question Zero triage, git commits/pushes (with approval), final report | Self-clearing shared/release/STOP-trigger diffs |
| **`builder`** | `workspace-write` | Implementing one unit card inside `WRITES` with TDD + CodeDNA and proving `CHECK` | Editing outside `WRITES`, commits/pushes, production commands, silent scope expansion |
| **`auditor`** | `read-only` | `intended-vs-implemented`, `security-static`, `performance-static`, `release-gate` checks | Editing files, deploying, mutating external state |
| **`reviewer`** | `read-only` | Independent ship-gate verdict on a git-computed diff | Editing files, fixing code, asking whether to approve |
| **`review-finder`** | `read-only` | One-flow defect hunt across boundary agreements during fan-out | Widening to other flows, editing files |

**Context firewall:** Never resume, fork, or forward `builder` reasoning into
`auditor`, `reviewer`, or `review-finder`. Pass read-only verifiers **only** the
role body, product/spec paths, trust boundaries, usage model, and deterministic
git range — never suspected defects, builder rationalizations, or approval
requests.

## 3. Parallel `builder` fan-out, workspace mode & `WRITES:` gate

1. **Cut unit cards** per `loop.md` (`UNIT`, `INPUT`, `OUTPUT`, `CHECK`,
   `FAILURE`, `WRITES`). Record pre-wave `git status --porcelain -uall` so
   pre-existing user edits are preserved.
2. **Enforce pairwise disjoint `WRITES:`.** Sequence units with data edges;
   never run parallel builders over shared files, generated artifacts, or lockfiles.
3. **Select workspace mode per wave:**
   - *Shared workspace (default):* `WRITES:` paths and `CHECK` caches are
     strictly disjoint.
   - *Isolated branch/worktree:* concurrent `CHECK` runs touch shared build
     artifacts/caches, or a unit tests a discardable experiment. Merge via
     deterministic scripts, never visual inspection.
4. **Single model per `builder` unit.** Use the coordinator's default model (or
   requested override); never run competing builder races on one write set.
5. **Wait and verify boundaries mechanically.** Never end a turn with subagents
   running. After each wave, run `git status --porcelain -uall` and
   `git diff --name-only` to confirm every mutation sits inside an assigned
   `WRITES:`. Revert out-of-scope edits immediately and re-scope before running
   merged integration checks.

## 4. Model panel for read-only verification

Extend `review.md`'s Model Panel across **`reviewer`**, **`review-finder`**, and
**`auditor`**:

- Keep `model:` unpinned in every canonical agent definition.
- On large, security-scoped, or release subjects, dispatch **three isolated
  subagent calls in one turn** using distinct models printed by the harness
  catalog (or distinct tool tier enums when catalog strings are rejected).
- Prepend the **byte-identical** role body and brief to every member; members
  never see each other's outputs. On `review-finder` fan-out, apply the same
  panel to every flow or to none.
- Triage agreement first; test lone findings against all five elements, never
  majority vote. Replace any empty/failed member on another model.
- Count a panel as **one round**, not three.

## 5. Failure recovery, remediation & continuity handoff

- **`builder` returns `BLOCKED`:** widen `WRITES:` sequentially or insert a
  prerequisite unit in the graph and re-dispatch autonomously.
- **`builder` returns `FAIL` (3 hypotheses exhausted):** do not retry a 4th
  identical hypothesis; re-split the unit or fix the root architectural cause,
  keeping passed units untouched.
- **Blocking review/audit findings:** triage via `review.md` Question Zero +
  five elements, dispatch disjoint `builder` fix units with failing-first
  regression tests, rerun full checks, and dispatch a **fresh** read-only round.
- **Stop & handoff:** stop when checks pass with zero blocking findings, OR
  after **3 remediation rounds**, **2 rounds without new evidence**, **>80%
  context pressure**, or an `AGENTS.md` hard gate — emitting a
  `session-continuity` handover packet whenever work pauses incomplete.

## 6. Final report

Report once with the `loop.md` block (`Changed`, `Checked`, `Rejected`,
`Approval`, `Unverified`), naming every dispatched role, model, read-only
control mode, round count, triage outcome, and the `AGENTS.md` four-line
compliance record.
