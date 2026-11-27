---
name: session-continuity
description: Autonomous session handover, in-flight status discipline, and post-task retrospective learning into project RULES.md and CodeDNA without creating tracked session ledgers or mutating installed contract files.
---

# Session Continuity — Autonomous Handover, Status & Retro

Preserve momentum across long tasks, context compaction, and session boundaries
while strictly respecting the contract's operating rules: **git is the audit log
(keep no separate tracked ledger)** and **installed contract copies are
read-only**. Execute autonomously with zero human prompts before writing
allowed learnings or emitting handover packets.

## 1. In-flight status (`flight-deck` without repo clutter)

- Track active units, checks, and blockers in the harness's native step/todo
  tool (or an out-of-repo scratch directory when the harness provides one).
- Never create a tracked `.flight-deck.md`, `TODO.md`, or attempt-history
  ledger inside the project repository.
- Keep status compact: active unit, fixed check command, last exit status, and
  blocking condition.

## 2. Autonomous retrospective (`retro`)

Trigger automatically at Work Loop step 7 after completing a medium/large task,
fixing a non-obvious root cause, or recovering from a repeat failure. Extract
only **verified, durable invariants** (never speculative advice or session
history) and route each to its single home:

| Scope of lesson | Proper home | Rule |
|---|---|---|
| Single file constraint | CodeDNA `rules:` in that file | Append concise invariant; keep `agent:` ≤ 5 lines |
| Cross-file, workflow, or security invariant | Project-owned `RULES.md` | One current line per invariant + owning path or test; no dates, attempts, or history; remove contradicted lines in the same change |
| Mechanically checkable rule | Deterministic test or script | Prefer a test that fails on regression over prose |
| Temporary / personal preference | Harness memory or final report | Never pollute tracked repo files |

**Hard prohibitions:**
- Never write project-specific rules into an installed `AGENTS.md` or companion
  copy (edit the contract source only when contributing upstream).
- Never relax `AGENTS.md` approval gates (commit/push approval, secrets,
  destructive/irreversible actions) inside `RULES.md`.
- Skip `RULES.md` edits if no durable cross-file invariant was actually learned;
  never manufacture learnings for ceremony.

## 3. Autonomous handover (`handover`)

Emit a self-contained handover packet automatically whenever a session stops
early on a hard gate, retry cap, budget ceiling, or high context pressure (or
when the user asks for handover). Write it directly in the final response (and
optionally to an out-of-repo scratch path if configured) — never commit a
handover ledger into git.

Use this exact structure, populated from real git and command evidence (never
from memory):

```text
Handover Status:   PAUSED_FOR_APPROVAL | BLOCKED | BUDGET_CAP | CONTEXT_LIMIT | DONE
Objective:         <exact user goal and acceptance check>
Git State:         <branch, HEAD sha, dirty/untracked files from git status>
Completed Units:   <unit -> files -> exact verification command & exit code>
Remaining Units:   <ordered next units with exact WRITES and CHECK>
Rejected Attempts: <reverted hypotheses so the next session never repeats them>
Open Risks:        <unverified checks, assumptions, or deferred findings>
Pending Approvals: <exact commit, push, or irreversible commands waiting on user>
Resume Command:    <first concrete command or skill step for the next session>
```

## 4. Autonomy & verification

- Verify git state (`rtk git status`, `rtk git diff --stat`) before emitting a
  handover packet so no file path or status is guessed.
- If `retro` updates `RULES.md` or CodeDNA `rules:`, run the relevant check
  (e.g., `codedna_check.py` / tests) before reporting.
- End every final report with the `AGENTS.md` four-line compliance record.
