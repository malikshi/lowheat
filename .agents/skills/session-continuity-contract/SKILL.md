---
name: session-continuity-contract
description: Use when tracking multi-unit engineering or general work, resuming from a prior handover or dirty workspace, pausing on an approval gate, retry cap, or context limit, or capturing post-task lessons into RULES.md and CodeDNA.
license: MIT
metadata:
  author: malikshi
  version: "1.0.0"
---

# Session Continuity — Status, Resume, Handover & Retro

Maintain continuity across multi-unit engineering or general work, context
limits, and session boundaries while enforcing two invariants: **git is the
audit log (no separate tracked ledger)** and **installed contract copies are
read-only**. Follow `references/loop.md` for unit cards, retry caps, and undo
gates. Run autonomously without prompting before updating allowed rule homes or
emitting handover packets.

## 1. In-flight status (zero workspace clutter)

- Track active unit cards, fixed `CHECK` commands, exit status, and blockers in
  the harness's native step/todo tool (or out-of-repo scratch when provided).
- Never create tracked `.flight-deck.md`, `TODO.md`, or attempt-history ledgers
  inside the repository or workspace.

## 2. Resume intake (`resume`)

When starting from a prior `Handover Status:` packet or dirty workspace:

1. **Trust disk over prose.** In git repos, run `rtk git status`,
   `rtk git log -n 5 --oneline`, and `git status --porcelain -uall` before
   editing. In non-git workspaces, inspect actual output files first.
2. **Re-prove completed work.** Re-run the `CHECK` commands or verification
   steps listed under `Completed Units` to catch drifted edits up front.
3. **Honor `Rejected Attempts`.** Never retry a hypothesis the prior session
   already disproved against the same check.
4. **Continue `Remaining Units`** in dependency order per `references/loop.md`
   (parallelizing ≥2 disjoint `WRITES:` units via `agent-teams-contract` when
   available).

## 3. Autonomous retrospective (`retro`)

Run automatically after medium/large tasks, non-obvious fixes, or multi-attempt
recoveries. Extract **only verified, durable invariants** to their single home:

| Lesson scope | Single home | Rule |
|---|---|---|
| Single-file code constraint | CodeDNA `rules:` in that file | Concise invariant; keep `agent:` ≤5 lines; run `codedna_check.py` |
| Cross-file, workflow, editorial, or trust-boundary invariant | Project-owned `RULES.md` | One current line + owning path or check; no dates or history; delete contradicted lines |
| Mechanically checkable rule | Deterministic test or script | Prefer a failing-on-regression test over prose |
| Temporary / user-local note | Harness memory or final report | Never write into tracked repo files |

**Hard prohibitions:**
- Never write project rules into installed `AGENTS.md`, companion, or skill
  copies (edit contract sources only when contributing upstream).
- Never relax hard gates (commit/push approval, secrets, destructive or
  irreversible actions) inside `RULES.md`.
- Skip `RULES.md` edits when no durable cross-file invariant was learned.
- Land tracked-file retro edits (CodeDNA headers, `RULES.md`, tests/scripts)
  before final independent review and `ship-check-contract` — or if added
  afterward, re-run touched checks, `codedna_check.py`, a fresh independent
  review round, and `ship-check-contract` Stage E (`release-gate` / `Ship
  Packet` refresh) whenever `ship-check-contract` already ran.

## 4. Autonomous handover (`handover`)

Emit a self-contained handover packet automatically on a hard gate, 3-attempt /
3-remediation cap, 2 rounds without new evidence, budget cap, or **>80% context
usage**.
Populate every field from verified disk and command output (never memory),
directly in chat or out-of-repo scratch:

```text
Handover Status:   PAUSED_FOR_APPROVAL | BLOCKED | BUDGET_CAP | CONTEXT_LIMIT | DONE
Objective:         <exact user goal and acceptance check>
Git State:         <branch, HEAD sha, dirty/untracked paths — or verified files if non-git>
Completed Units:   <unit -> files -> exact check & exit status>
Remaining Units:   <ordered next units with exact WRITES and CHECK>
Rejected Attempts: <reverted hypotheses so the next session never repeats them>
Open Risks:        <unverified checks, assumptions, or deferred findings>
Pending Approvals: <exact commit, push, or irreversible commands waiting on user>
Resume Command:    <first concrete command or skill step for the next session>
```

End every non-trivial final report with the four-line Compliance record
(`Size`, `Skill`, `Commands`, `Review`).
