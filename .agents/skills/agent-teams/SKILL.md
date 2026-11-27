---
name: agent-teams
description: Autonomous multi-subagent orchestration on the host harness's own primitives. Use when delegating parallel build units, independent audits, or multi-model verification panels.

# Agent Teams — Autonomous Native Subagent Orchestration

Coordinate multiple specialized subagents inside the **current harness** using
that harness's own subagent mechanism. Run end-to-end autonomously; pause only
on `AGENTS.md` hard gates (commit/push unless pre-approved,
irreversible/production mutations, secrets, or Confusion protocol) or
retry/budget caps.

## 1. Native dispatch ladder

Always use the host harness's subagent mechanism along this ladder without
asking the user:

1. **Installed canonical subagent** (`builder`, `auditor`, `reviewer`,
   `review-finder`) when the harness loads an agent directory.
2. **Fresh runtime subagent** (`define_subagent` / generic worker / `research`
   for read-only roles) when the harness has subagent tools without an agent
   directory, or in project scope — read the
   byte-identical role body from this skill's `references/{builder,auditor,reviewer,review-finder}.md`
   verbatim and prepend it to the brief (or use the inline fallback contracts
   below when running in project scope without installed skills).
3. **Single-session fallback** only when the harness exposes zero subagent
   tools: execute sequentially in-session, run the full verification checklist
   inline, and disclose `Review: unavailable (...)` honestly (never fake
   independence).

Never resume or fork the coordinator's or builder's context for read-only
verification (`auditor`, `reviewer`, `review-finder`).

### Inline fallback contracts (project scope without installed skills)

- **`builder` (`workspace-write`):** Execute one unit card (`UNIT`, `INPUT`,
  `OUTPUT`, `CHECK`, `FAILURE`, `WRITES`) with TDD strictly inside `WRITES:`,
  cap at 3 hypotheses, never commit or push, and return
  `UNIT`, `VERDICT: PASS | FAIL | BLOCKED`, `REASON`, `CHANGED`, `CHECKED`,
  `REJECTED`, `EVIDENCE`, `SCOPE`, `NEXT`.
- **`auditor` (`read-only`):** Run requested/inferred modes
  (`intended-vs-implemented`, `security-static`, `performance-static`,
  `release-gate`) using five-element refutation (`Expectation`, `Trigger`,
  `Defect`, `Evidence`, `Impact`, `Refutation`, `Remedy`, `Verification`), edit
  nothing, and emit `Audit scope:`, `Modes run:`, `Comparison baseline:`,
  `Gate verdict: GO | NO-GO | N/A`, ranked findings, and `Coverage:`.

## 2. Role ownership & delegation boundaries

| Role | Access | Owns | Never owns |
|---|---|---|---|
| **Coordinator** (you) | full | Problem framing, unit graph, disjoint write sets, integration/merge checks, triage, git commits/pushes (with approval), hard gates, final report | Self-clearing shared/release/STOP-trigger diffs |
| **`builder`** | `workspace-write` | Implementing one bounded unit card inside `WRITES` with TDD and proving it via `CHECK` | Editing outside `WRITES`, commits/pushes, production commands, widening scope silently |
| **`auditor`** | `read-only` | `intended-vs-implemented`, `security-static`, `performance-static`, `release-gate` readiness | Editing files, deploying, mutating external state |
| **`reviewer`** | `read-only` | Independent ship-gate verdict on a git-computed diff | Editing files, fixing code, asking whether to approve |
| **`review-finder`** | `read-only` | One-flow correctness/security/performance defect hunt during fan-out | Widening to other flows, editing files |

Keep small (1–2 file mechanical) tasks solo in the coordinator — never spawn a
subagent for ceremony.

## 3. Parallel `builder` fan-out & write isolation

1. **Split into unit cards** per `loop.md`:
   ```text
   UNIT:    what this unit delivers
   INPUT:   files, specs, or decisions to read
   OUTPUT:  artifact or observable result
   CHECK:   fixed command or rubric that proves the output
   FAILURE: named state that means this unit did not pass
   WRITES:  exact paths or globs this unit may create or edit
   ```
2. **Enforce strict disjoint `WRITES:`.** Never dispatch two `builder` workers
   in parallel against overlapping files, shared generated artifacts, or shared
   caches. Sequence dependent units by data edge.
3. **Single model per `builder` unit.** Run each `builder` on the coordinator's
   default model (or an explicit per-run override when requested). Do not run
   competing `builder` races on the same write set.
4. **Worktree / branch isolation** only for risky or experimental units that
   may be discarded cleanly; integrate via deterministic scripts and full
   integration tests, never by visual confidence.
5. **Wait and integrate.** Never end a turn with spawned subagents still
   running. Verify every `builder` stayed within `WRITES` (`git status` / diff)
   and rerun the merged integration check yourself.

## 4. Model Panel for read-only verification

Buy cross-model coverage by extending `review.md`'s Model Panel to
**`auditor`**, **`reviewer`**, and **`review-finder`**:

- Keep `model:` unpinned in every canonical agent definition.
- On large, security-scoped, or release subjects, dispatch **three isolated
  subagent calls in one turn** with distinct models printed by the harness's
  catalog (or distinct tool tier enums when the tool rejects catalog strings).
- Give every member the **byte-identical** role body and brief; members never
  see each other's reports.
- Triage agreement first; check lone findings by the full five-element rule,
  never by majority vote. A failed or empty member is not silent approval —
  name it and rerun on another available model.
- A panel counts as **one round**, not three.

## 5. Autonomous failure handling & stopping rules

- **`builder` returns `BLOCKED` (missing path outside `WRITES`):** update the
  unit graph to either widen that unit sequentially or add a prerequisite unit,
  then re-dispatch without asking the user (unless blocked on a hard gate).
- **`builder` returns `FAIL` (3 hypotheses exhausted):** do not retry the same
  hypothesis. Re-plan the split or resolve the root cause directly, keeping
  passed units untouched.
- **Verification finds blocking defects:** triage via `review.md` Question Zero
  + five elements, dispatch a targeted `builder` fix unit with a regression
  test, rerun full checks, and dispatch a **fresh** `auditor`/`reviewer` round.
- **Stop condition:** all checks pass and no INTRODUCED finding above Low (and
  no CRITICAL/HIGH of any age), OR two consecutive rounds produce no new
  evidence, OR the round/retry cap (3 remediation rounds) is hit, OR an
  `AGENTS.md` hard gate requires explicit human approval.

## 6. Final report

Report once using the `loop.md` block (`Changed`, `Checked`, `Rejected`,
`Approval`, `Unverified`), naming every subagent role/model dispatched, round
counts, triage outcomes, and the four-line `AGENTS.md` compliance record.
