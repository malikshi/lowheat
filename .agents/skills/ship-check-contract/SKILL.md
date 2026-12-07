---
name: ship-check-contract
description: Use for independent code review, security audits, PR/merge readiness checks, or pre-release ship gates.
license: MIT
metadata:
  version: "2.0.4"
---

# Ship Check Contract

Independent review and release-gate workflow using read-only subagents.

## References

- `references/review.md` — Diff range resolution, evidence format, severity gate, round caps, and multi-model panel rules.
- `references/reviewer.md` — Independent code/diff reviewer role.
- `references/auditor.md` — Security & release-gate auditor role.
- `references/builder.md` — Scoped remediation worker role (only if user approves fixes).

## Procedure

1. **Compute exact subject:** Resolve `BASE` via `git merge-base` (or empty tree on unborn `HEAD`) plus uncommitted working-tree changes per `references/review.md`. Never review `HEAD..HEAD`.
2. **Dispatch read-only review:**
   - Run fresh `reviewer` for correctness, edge cases, and regressions.
   - Run fresh `auditor` for security STOP triggers, packaging/manifest checks, or release gates.
   - If subagents are unavailable, execute the same read-only checklist in-session and note the fallback.
3. **Enforce gate:**
   - **BLOCK / NO-GO:** Any `CRITICAL`, `HIGH`, or `INTRODUCED MEDIUM` finding.
   - **Fix loop:** Cap at 2 review-and-fix rounds (3 max for security-critical changes); re-run tests after every fix.
4. **Emit decision packet:** Report verdict (`APPROVE`/`WARN`/`BLOCK` or `GATE: GO`/`NO-GO`), verified checks, findings by severity/age, and residual risks.
