# Execution Loop & Continuity

Load when: work spans more than one step, fan-out is possible, retries matter, or the session pauses mid-task. Trivial edits need none of this.

## 1. The Work Loop

| Step | Do | Gate to advance |
|---|---|---|
| 1 Size | Read `RULES.md` and the exact files; classify Trivial, Standard, or High-Risk | Files named, size stated |
| 2 Plan | Note affected files, edge cases, and the exact verification command | Command is exact and runnable |
| 3 Implement | Smallest complete diff that fixes the root cause | Nothing changed outside task files |
| 4 Verify | Run that command **after the final edit** | Output observed, not assumed |
| 5 Review | Self-review the diff; add independent review when `review.md` requires it | Gate verdict recorded |
| 6 Report | `Changed -> Verified -> Risks -> Next`; stop before `git commit`/`git push` | Report delivered; commit only with approval |

Re-size at any step: a new area, a Security STOP surface, or a second unit sends you back to step 1 (see **Escalate mid-flight** in `AGENTS.md`).

## 2. Bounded Retries

Classify before retrying:
- **Code failure** (wrong behavior, failing assertion, bad output): cap at **3 distinct attempts** per failing check. Each attempt tests a new root-cause hypothesis—never re-run the same command or re-apply the same patch.
- **Environmental failure** (missing tool, permissions, network, disk, or a known platform gap): costs no attempt. Confirm it is outside your change, keep the evidence, and report it instead of retrying.

After 3 code attempts: stop, state what was tested, show the command, exit code, and first failing line (not the whole log), and propose the narrowest next option.

## 3. Parallel Fan-Out (Optional)

Dispatch `builder` subagents only for independent units with **disjoint write paths**. Cap at **4 concurrent builders**; queue the rest.

1. **Baseline:** record `git status --short` and `HEAD` (or unborn-branch state) before dispatch. This is the rollback point.
2. **Unit brief:** one goal, acceptance criteria, exact `WRITES` paths, and the verification command. Require the `builder` Return Format back.
3. **Unit gate:** accept a unit only on `PASS` with a verification transcript; `PASS` without command output is `FAIL`, and `BLOCKED` never justifies a write outside `WRITES`.
4. **Integration gate:** after a unit returns `PASS`, confirm `git status --short` and `git diff --name-only` stay inside its `WRITES`. A unit that wrote outside `WRITES` is failed, not merged:
   - Restore only that unit's paths (`git checkout <baseline> -- <paths>`), and only if no one else has edited them.
   - Keep the passing units; re-dispatch the failed unit narrower or do it yourself.
5. **Full verification once** across the combined state. Per-unit passes are not an integrated pass.
6. **Single-session fallback:** run the same units sequentially when subagents are unavailable.

## 4. Session Handover

When pausing mid-task or handing off across sessions, write exactly these five parts:

- **Goal:** One-sentence objective and definition of done.
- **Completed & Verified:** Files changed and exact commands that passed.
- **Open / Blocked:** Unfinished items, failing checks, or unresolved questions.
- **Exact Next Step:** The concrete first command or edit to resume cleanly.
- **Constraints:** Key decisions or repo invariants that must not be violated.
