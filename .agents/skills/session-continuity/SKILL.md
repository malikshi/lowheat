---
name: session-continuity
description: Use when tracking multi-unit in-flight state, resuming from a prior handover or dirty worktree, pausing on an approval gate, retry cap, or context limit, or capturing post-task lessons into RULES.md and CodeDNA.
---

# Session Continuity — Status, Resume, Handover & Retro

Maintain continuity across multi-unit execution, context limits, and session
boundaries while enforcing two contract invariants: **git is the audit log (keep
no separate tracked ledger)** and **installed contract copies are read-only**.
Run autonomously without prompting before updating allowed rule homes or
emitting handover packets.

## 1. In-flight status (zero repo clutter)

- Track active unit cards, fixed `CHECK` commands, exit codes, and blockers in
  the harness's native step/todo tool (or an out-of-repo scratch directory when
  provided).
- Never create tracked `.flight-deck.md`, `TODO.md`, or attempt-history ledgers
  inside the repository.

## 2. Resume intake (`resume`)

When starting from a prior `Handover Status:` packet or entering a dirty
worktree mid-task:

1. **Trust disk over prose.** Run `rtk git status`, `rtk git log -n 5 --oneline`,
   and `git status --porcelain -uall` before editing anything.
2. **Re-prove completed work.** Re-run the `CHECK` commands listed under
   `Completed Units` (or the module suite) so drifted edits are caught up front.
3. **Honor `Rejected Attempts`.** Never re-try a hypothesis the prior session
   already proved false against the same check.
4. **Continue `Remaining Units`** in dependency order via `loop.md` (and
   `agent-teams` when ≥2 remaining units have disjoint `WRITES:`).

## 3. Autonomous retrospective (`retro`)

Run automatically at Work Loop step 7 after medium/large tasks, non-obvious
bug fixes, or multi-attempt recoveries. Extract **only verified, durable
invariants** and route each to its single home:

| Lesson scope | Single home | Rule |
|---|---|---|
| Single-file constraint | CodeDNA `rules:` in that file | Concise invariant; keep `agent:` ≤5 lines; run `codedna_check.py` |
| Cross-file, workflow, or trust-boundary invariant | Project-owned `RULES.md` | One current line + owning path or test; no dates, attempts, or history; delete contradicted lines in the same change |
| Mechanically checkable rule | Deterministic test or script | Prefer a failing-on-regression test over prose |
| Temporary / user-local note | Harness memory or final report | Never write into tracked repo files |

**Hard prohibitions:**
- Never write project-specific rules into an installed `AGENTS.md` or companion
  copy (edit contract sources only when contributing upstream).
- Never relax `AGENTS.md` hard gates (commit/push approval, secrets,
  destructive/irreversible actions) inside `RULES.md`.
- Skip `RULES.md` edits when no durable cross-file invariant was learned.

## 4. Autonomous handover (`handover`)

Emit a self-contained handover packet automatically whenever a session pauses on
an `AGENTS.md` hard gate, hits the 3-attempt / 3-remediation cap or 2 rounds
without new evidence, or crosses **80% context usage** (`AGENTS.md` last-20%
rule). Populate every field from verified git and command output (never memory),
outputting directly in chat (or out-of-repo scratch) without committing a
handover file:

```text
Handover Status:   PAUSED_FOR_APPROVAL | BLOCKED | BUDGET_CAP | CONTEXT_LIMIT | DONE
Objective:         <exact user goal and acceptance check>
Git State:         <branch, HEAD sha, dirty/untracked paths from git status>
Completed Units:   <unit -> files -> exact verification command & exit code>
Remaining Units:   <ordered next units with exact WRITES and CHECK>
Rejected Attempts: <reverted hypotheses so the next session never repeats them>
Open Risks:        <unverified checks, assumptions, or deferred findings>
Pending Approvals: <exact commit, push, or irreversible commands waiting on user>
Resume Command:    <first concrete command or skill step for the next session>
```

End every final report with the `AGENTS.md` four-line compliance record.
