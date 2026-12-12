# Execution Loop & Continuity

Load when: work spans more than one step, fan-out is possible, retries matter, or the session pauses mid-task. Trivial edits need none of this.

## 1. The Work Loop

| Step | Do | Gate |
|---|---|---|
| 1 Size | Read `RULES.md` and the files; classify Trivial/Standard/High-Risk | Files named, size stated |
| 2 Plan | Note affected files, edge cases, and the exact verification command | Command is runnable |
| 3 Implement | Smallest complete diff that fixes the root cause | Nothing changed outside task files |
| 4 Verify | Run that command **after the final edit** | Output observed, not assumed |
| 5 Review | Self-review; add independent review when `review.md` requires it | Gate verdict recorded |
| 6 Report | `Changed -> Verified -> Risks -> Next`; stop before commit/push | Report delivered; commit only with approval |

Re-size at any step: a new area, STOP surface, or second unit means back to step 1.

## 2. Bounded Retries

- **Code failure** (wrong behavior, failed assertion): cap at **3 distinct attempts** per check; each attempt tests a new hypothesis—never re-run the same command or patch.
- **Environmental failure** (missing tool, permissions, network, disk, platform gap): costs no attempt—confirm it is outside your change and report it with evidence.

After 3: stop, show the command, exit code, first failing line, and the narrowest next option.

## 3. Parallel Fan-Out (Optional)

Dispatch `builder` subagents only for independent units with **disjoint write paths**; cap at **4 concurrent**, queue the rest.

1. **Baseline:** record `git status --short` and `HEAD` before dispatch: the rollback point.
2. **Unit brief:** one goal, acceptance criteria, exact `WRITES` paths, and the verification command; return the `builder` format.
3. **Unit gate:** accept `PASS` only with a verification transcript; `PASS` without output is `FAIL`, and `BLOCKED` never justifies a write outside `WRITES`.
4. **Integration gate:** after `PASS`, confirm `git status --short` and `git diff --name-only` stay inside `WRITES`; a unit that wrote outside is failed, not merged:
   - Restore only its paths (`git checkout <baseline> -- <paths>`), and only if no one else touched them.
   - Keep passing units; re-dispatch the failed one narrower or do it yourself.
5. **Full verification once** on the combined state; per-unit passes are not integrated.
6. **No subagents:** run the same units sequentially.

## 4. Session Handover

When pausing or handing off, write five parts:

- **Goal:** One-sentence objective and definition of done.
- **Completed & Verified:** Files changed and exact commands that passed.
- **Open / Blocked:** Unfinished items, failing checks, open questions.
- **Exact Next Step:** The first command or edit to resume.
- **Constraints:** Decisions and repo invariants that must hold.

## 5. Design Contest (Optional)

For decisions expensive to reverse (API, schema, security):

1. **Propose:** 3 designers, one brief, no peer visibility; each returns a design and rationale.
2. **Cross-review:** each reviews the other two, keeps what survives, records rejections; repeat once.
3. **Vote:** judges who did not design rank the finalists on preserved invariants, clarity, and cost; Borda (N-1..0) wins, ties to preserved invariants.
4. **Graft, don't crown:** ship the winner plus only verified fixes from runners-up, and record winner, ranking, and rejected grafts.
5. **Gate:** the vote chooses; the ship gate still applies.
