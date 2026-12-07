# Execution Loop & Continuity

Load this file for Standard/High-Risk tasks, parallel subagent fan-out, or session handover.

## 1. The Work Loop

1. **Read & Size:** Read project `RULES.md` (if present) and the exact files involved. Classify task as Trivial, Standard, or High-Risk.
2. **Plan (Standard/High-Risk):** Identify affected files, edge cases, and the exact verification command before editing. Keep the plan brief and actionable.
3. **Implement:** Apply the smallest complete diff that solves the root cause. Stay strictly inside scope.
4. **Verify:** Run the relevant build, lint, and test commands **after the final edit**. If dependencies, configs, or generated files change, re-run verification.
5. **Review:** Self-review every non-trivial diff. Trigger independent review (`review.md`) for shared-branch merges, High-Risk changes, Security STOP triggers, or explicit user requests.
6. **Report & Deliver:** Summarize changed files, exact verification commands and outcomes, and any open risks. Wait for explicit approval before `git commit` or `git push`.

## 2. Bounded Retries

- Cap debugging at **3 distinct attempts** per failing check or hypothesis.
- Each attempt must test a new root-cause hypothesis—never blindly re-run the same failing command or patch.
- If still failing after 3 attempts, stop, state what was tested, show the concrete error evidence, and propose the narrowest next option.

## 3. Parallel Fan-Out (Optional)

Fan out to `builder` subagents only when tasks are genuinely independent with **disjoint write scopes**:

1. **Baseline:** Record clean git state (`git status --short`, current `HEAD` or unborn-branch state) before dispatching workers.
2. **Unit Brief:** Give each `builder` one focused prompt containing:
   - Goal and acceptance criteria
   - Exact allowed write paths (`WRITES`)
   - Verification command to run
3. **Integration Gate:** After workers return, verify `git status --short` and `git diff --name-only` stay within each passing unit's `WRITES` list. Reject or isolate any out-of-scope modification, then run full integrated verification once across the combined state.
4. **Single-Session Fallback:** If subagents are unavailable, execute the same scoped units sequentially in one session.

## 4. Session Handover

When pausing mid-task or handing off across sessions, write a concise 5-part handover:

- **Goal:** One-sentence objective and definition of done.
- **Completed & Verified:** Files changed and exact commands that passed.
- **Open / Blocked:** Unfinished items, failing checks, or unresolved questions.
- **Exact Next Step:** The concrete first command or edit to resume cleanly.
- **Constraints:** Key decisions or repo invariants that must not be violated.
