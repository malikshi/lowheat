---
name: agent-teams-contract
description: Use when a task has 2+ independent engineering or general work units with disjoint write sets, needs isolated read-only verification or critique, or widens review across a multi-model panel.
license: MIT
metadata:
  author: malikshi
  version: "1.0.0"
---

# Agent Teams — Autonomous Native Subagent Orchestration

Coordinate specialized subagents inside the **current harness** via native
subagent tools for engineering (disjoint code/test waves, diff and security
reviews) and general work (disjoint research, spec, doc, or analysis units, and
3-model critique panels). Run end-to-end autonomously; pause only on hard gates
(commit/push unless pre-approved, irreversible/production actions, secrets,
Confusion protocol) or bounded caps.

Keep `small` (1–2 file mechanical) or tightly coupled single-artifact tasks
**solo in the coordinator** — never spawn subagents for ceremony.

## 1. Native dispatch ladder

1. **Installed canonical subagent** (`builder`, `auditor`, `reviewer`,
   `review-finder`) when the harness loads an agent directory.
2. **Fresh runtime subagent** (`define_subagent` / generic worker / `research`
   for read-only roles) when no agent directory exists or running standalone —
   prepend the matching bundled role body verbatim from `references/builder.md`,
   `references/auditor.md`, `references/reviewer.md`, or
   `references/review-finder.md` (or use the inline fallback contracts below if
   references are absent).
3. **Single-session fallback** only when zero subagent tools exist: execute
   sequentially in-session, run full checks inline, and disclose
   `Review: unavailable (no subagent runner; inline five-element review
   completed)` without faking independence.

### Inline fallback contracts (when bundled references are absent)

- **`builder` (`workspace-write`):** Execute one unit card (`UNIT`, `INPUT`,
  `OUTPUT`, `CHECK`, `FAILURE`, `WRITES`) strictly inside `WRITES:` (TDD +
  CodeDNA for code; source/rubric check for general work), 3-hypothesis cap,
  never commit/push; return `UNIT`, `VERDICT: PASS | FAIL | BLOCKED`, `REASON`,
  `CHANGED`, `CHECKED`, `REJECTED`, `EVIDENCE`, `SCOPE`, `NEXT`.
- **`auditor` (`read-only`):** Run requested/inferred modes
  (`intended-vs-implemented`, `security-static`, `performance-static`,
  `release-gate`) via five-element refutation, edit nothing; emit `Audit scope:`,
  `Modes run:`, `Comparison baseline:`, `Read-only controls:`,
  `Gate verdict: GO | NO-GO | N/A`, `[INTRODUCED|PRE-EXISTING]` findings,
  `Coverage:`.
- **`reviewer` (`read-only`):** Answer "what would block or break this release
  or deliverable?" from git range or artifacts, specs, and usage model; edit
  nothing; emit `Review scope:`, `Comparison baseline:`, `Selected dimensions:`,
  `Read-only controls:`, five-element `[INTRODUCED|PRE-EXISTING]` findings,
  `Coverage:`.
- **`review-finder` (`read-only`):** Trace both sides of every agreement in one
  flow or section (`correctness`, `performance`, `security`); edit nothing; emit
  `Read-only controls:`, five-element `[INTRODUCED|PRE-EXISTING]` findings,
  `Coverage:`.

## 2. Role ownership & context firewall

| Role | Access | Owns | Never owns |
|---|---|---|---|
| **Coordinator** | full | Framing, unit graph, disjoint `WRITES:`, merge checks, Question Zero triage, approved commits, final report | Self-clearing gated diffs |
| **`builder`** | `workspace-write` | One unit card inside `WRITES:` (code, docs, research, specs) + `CHECK` | Edits outside `WRITES:`, commits, prod ops |
| **`auditor`** | `read-only` | Spec-drift, static security/perf, release-gate, claims-vs-sources audits | Editing files, deploys, external mutations |
| **`reviewer`** | `read-only` | Independent ship/quality verdict on git diff or deliverables | Editing files, asking whether to approve |
| **`review-finder`** | `read-only` | One-flow or one-section boundary-agreement hunt | Widening scope, editing files |

**Context firewall:** Never resume, fork, or forward `builder` reasoning into
`auditor`, `reviewer`, or `review-finder`. Pass read-only verifiers **only** the
role body, spec/source paths, trust boundaries, usage model, and deterministic
git range or artifact list — never suspected defects, builder rationalizations,
or approval requests.

## 3. Parallel `builder` fan-out, workspace mode & `WRITES:` gate

1. **Cut unit cards** per `references/loop.md` (`UNIT`, `INPUT`, `OUTPUT`,
   `CHECK`, `FAILURE`, `WRITES`). Before every wave, capture a pre-wave
   baseline: in git repos, record `git rev-parse -q --verify HEAD || echo
   unborn`, current branch/ref (`git symbolic-ref -q HEAD || echo detached`),
   `git status --porcelain -uall`, `git diff --binary`, `git diff --cached
   --binary`, and content hashes of all pre-existing untracked files; in
   non-git workspaces, record pre-wave paths and content hashes.
2. **Enforce pairwise disjoint `WRITES:`.** Sequence data dependencies; never
   parallelize over shared files, generated artifacts, lockfiles, global caches,
   ports, or external state.
3. **Select workspace mode per wave:**
   - *Shared workspace (default):* `WRITES:` paths and repo-local `CHECK`
     caches are strictly disjoint.
   - *Separate `git worktree`:* concurrent `CHECK` runs collide on repo-local
     build caches/artifacts (never switch branches in a shared checkout during a
     concurrent wave) **and** each unit's `INPUT` and `WRITES:` are clean at
     `HEAD` (otherwise sequence in the primary workspace). Verify each
     worktree's `HEAD`/ref did not move and its changes stay inside `WRITES:`
     relative to `HEAD`, apply only each `VERDICT: PASS` unit's `WRITES:` delta
     back to the primary tree via deterministic patch/copy without `git commit`
     (discarding `FAIL`/`BLOCKED`/aborted worktrees), and remove temporary
     worktrees before merged checks. Reserve an isolated branch (or worktree)
     for sequential discardable experiments.
4. **Single model per `builder` unit.** Use coordinator default (or requested
   override); never run competing builder races on one write set.
5. **Verify boundaries mechanically.** Never end a turn with subagents running.
   After every wave (including the primary checkout after worktree patch-back),
   in git repos confirm `git rev-parse -q --verify HEAD || echo unborn` and
   branch/ref are unchanged and compare `git status --porcelain -uall`, `git
   diff --binary`, `git diff --cached --binary`, and pre-existing untracked
   content hashes outside `PASS` units' `WRITES:` against the pre-wave baseline
   (or pre/post paths and content hashes outside `PASS` units' `WRITES:` in
   non-git workspaces). Revert clean tracked files or remove newly created
   files outside `PASS` units' `WRITES:`; if `HEAD`/ref moved or any
   pre-existing dirty, untracked, or non-git file outside `PASS` units'
   `WRITES:` drifted, stop `BLOCKED` immediately without clobbering user work
   before merged checks.

## 4. Model panel for read-only verification

Apply `references/review.md`'s Model Panel across **`reviewer`**,
**`review-finder`**, and **`auditor`** (large/security/release code reviews or
high-stakes general critique/audit panels):

- Keep `model:` unpinned in canonical agent definitions.
- Dispatch **three isolated calls in one turn** using distinct harness catalog
  models (or distinct tool tiers if catalog IDs are rejected).
- Prepend the **byte-identical** role body and brief to each member; members
  never see each other's outputs. Apply the same panel to all `review-finder`
  flows or none.
- Triage agreement first; test lone findings by all five elements, never votes.
  Replace empty/failed members on another model. One panel = **one round**.

## 5. Failure recovery, remediation & handoff

- **`builder` `BLOCKED`:** widen `WRITES:` sequentially or add a prerequisite
  unit and re-dispatch autonomously.
- **`builder` `FAIL` (3 hypotheses exhausted):** never retry a 4th identical
  hypothesis; re-split or fix root cause, leaving passed units untouched.
- **Blocking findings:** triage via `references/review.md` Question Zero + five
  elements, dispatch disjoint `builder` fix units (failing-first regression test
  for code), rerun full checks, and run a **fresh** read-only round.
- **Stop & handoff:** stop on green checks with zero blockers, OR after **3
  remediation rounds**, **2 rounds without new evidence**, **>80% context
  pressure**, or a hard gate — emit a handover packet
  (`session-continuity-contract` or inline).

## 6. Final report

Report once with the `references/loop.md` block (`Changed`, `Checked`,
`Rejected`, `Approval`, `Unverified`), naming roles, models, read-only controls,
rounds, triage outcomes, and the four-line Compliance record (`Size`, `Skill`,
`Commands`, `Review`).
