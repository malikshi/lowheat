---
name: ship-check-contract
description: Use for independent code review, security audits, PR/merge readiness checks, or pre-release ship gates.
license: MIT
metadata:
  version: "2.0.4"
---

# Ship Check Contract

Read-only review and release gate.

## Skip or Apply

| Situation | Do |
|---|---|
| Review, audit, merge-ready, or ship-ready request | Run the procedure below |
| Your own diff needs a first pass | Author self-review only; independent review needs someone who did not write it |
| No diff, nothing changed, or a process question | Answer; nothing to gate |

## Reference by Symptom

| Symptom | Read |
|---|---|
| Need the diff range, findings format, severity table, or round cap | `references/review.md` |
| Correctness, regressions, edge cases | `references/reviewer.md` |
| Security boundary, packaging, release gate | `references/auditor.md` |
| Approved fixes to apply afterwards | `references/builder.md` |

## Procedure

1. **Compute subject:** resolve `BASE` as in `references/review.md`; never review `HEAD..HEAD`; include staged, unstaged, and untracked files.
2. **Dispatch fresh read-only roles:** `reviewer` for correctness, `auditor` for Security STOP triggers, packaging, or release gates. If subagents are unavailable, run the same checklist in-session and say so.
3. **Enforce the gate:** any `CRITICAL`, `HIGH`, or `INTRODUCED MEDIUM` finding -> `BLOCK` / `GATE: NO-GO`. Fix loop cap: 2 rounds (3 for security-critical), tests re-run after each.
4. **Decision packet:** verdict, checks verified with outcomes, findings as `[SEVERITY][AGE] file:line` lines, and residual risks.
