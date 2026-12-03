# The Loop

Companion to `AGENTS.md` → The Work Loop. This file is the unit-level method
for multi-unit, risky, or long-running work — engineering or general
deliverables (docs, research, analysis, specs). `AGENTS.md` stays authoritative,
including Precedence, approval gates, and the Commit rule. Step 0 covers Work
Loop 1; Steps 1–2 cover 2–4; Work Loop 5 Merge, then review is Steps 3–4;
Steps 5–7 cover 6–7.

Built around one tight cycle: make one change, measure it against a fixed
check, keep it if it passes, revert it if it does not. This version keeps the
unit graph, bounded retries, structured unit returns, and a current
project-owned `RULES.md` rulebook for cross-file invariants. Git is the audit
log; attempts are reported, not kept as a second ledger.

## Contract with the user

- **The check decides, not confidence.** "Looks good", "I'm confident", and a
  green-looking diff never count as passing.
- **Everything before the final report is self-verified.** Execute autonomously
  without pausing for plan or step confirmations; ask the user only for what
  `AGENTS.md` says needs approval — irreversible actions, destructive
  operations, production mutations, a commit, or a push (unless already
  approved in the request). Do not defer a required approval to the end, and do
  not treat "approve only the final step" as permission to do irreversible work
  earlier. Nothing here waives the Confusion protocol or independent review.
- **Preserve user work.** Revert only the current unit's own edits. Never reset,
  checkout over, or delete unrelated changes. Use an isolated worktree or branch
  for an experiment that may need to be discarded.

## Step 0 — Write the check first (Work Loop 1)

Before changing code or drafting a deliverable, write the pass condition as
something a program or explicit rubric can evaluate:

- a command and its expected exit code;
- a schema or fixture comparison;
- a diff boundary that names the allowed paths;
- a lint, format, type, link, or contract check;
- for research, writing, or judgment work, source/citation verification, an
  eval, or a documented rubric with a pass threshold.

For code behavior work this is the failing test (RED). For docs, research,
analysis, specs, or config it is a syntax, link, citation, rubric, schema,
marker, or diff check. If no check can be written, stop and report
`NEEDS_CONTEXT` or name the manual evidence that will settle it.

Record the check in the plan. A check that cannot fail is not a check.

## Step 1 — Read and split into units (Work Loop 2–3)

Read the files or source material you will touch first — including project
`RULES.md` when present, and CodeDNA headers and tests for code (locating code
via `semble.md`'s Discovery ladder). If resuming from a prior handover or dirty
workspace, run `session-continuity-contract` resume intake first (trust disk
over prose, re-prove `Completed Units`, and honor `Rejected Attempts`). Before
every wave, capture a pre-wave baseline: in git repos, record `git rev-parse
-q --verify HEAD || echo unborn`, current branch/ref (`git symbolic-ref -q HEAD
|| echo detached`), `git status --porcelain -uall`, `git diff --binary`, `git
diff --cached --binary`, and content hashes of all pre-existing untracked files;
in non-git workspaces, record the pre-wave path list and content hashes.

Cut the task into the smallest independent units. Every unit carries one card:

```text
UNIT:    what this unit delivers
INPUT:   files, data, or decisions it reads
OUTPUT:  the artifact or observable result it produces
CHECK:   the fixed command or rubric that proves the output
FAILURE: the named state that means this unit did not pass
WRITES:  the exact paths or globs this unit may create or edit
```

- One job per unit. If a unit needs two checks, it is usually two units.
- Reject incomplete cards: if `UNIT`, `CHECK`, or `WRITES` is missing, stop and
  return `VERDICT: BLOCKED` — never guess an unbounded write set.
- Draw an edge only when one unit reads another unit's output.
- Track active unit cards and checks in the harness's native step/todo tool or
  out-of-repo scratch — never create tracked `.flight-deck.md`, `TODO.md`, or
  attempt-history ledgers inside the repository.
- Run units in parallel only when their `WRITES:` sets are pairwise disjoint
  and their checks share no global/external cache, port, or external state.
  "No shared variable" is not enough: shared files, generated artifacts,
  lockfiles, global/external caches, ports, and external state are edges that
  must be sequenced even with worktrees. Use a **shared workspace** when
  `WRITES:` and repo-local build/test caches are disjoint; use a **separate
  `git worktree`** (never a bare branch switch in a shared checkout) when
  concurrent checks collide on repo-local build caches or artifacts **and**
  each unit's `INPUT` and `WRITES:` are clean at `HEAD` (otherwise sequence in
  the primary workspace); reserve an isolated branch (or worktree) for
  sequential discardable experiments.
- Assign a single model per `builder` unit (never run competing builder races
  on one write set).
- A small task is one unit. Do not manufacture a graph for ceremony.
- Reuse existing code, templates, or prior work before adding a unit
  (`ponytail.md`).

## Step 2 — Run one unit (Work Loop 4)

For each unit: make one change, run its fixed check, keep it if it passes,
revert it if it does not.

- **Code and behavior units:** Follow TDD (`RED → GREEN → IMPROVE`), climb the
  simplicity ladder (`ponytail.md`), maintain CodeDNA L1 headers, L2 `Rules:`,
  and comment audit on edited commented source files (never `.md`, `.json`, or
  plain text), and run `codedna_check.py` when present.
- **General deliverable units:** Ground every fact in `INPUT`, repository code,
  or cited sources, mark assumptions and unknowns explicitly, and prove the
  result against the rubric, source, or schema `CHECK`.
- **Stay inside `WRITES:`.** If completing the unit requires editing any path
  outside `WRITES:`, stop without partial edits and return `VERDICT: BLOCKED`
  naming the missing paths so the coordinator re-scopes or adds a prerequisite
  unit.
- **Preserve existing and dirty files.** Revert only this unit's change;
  preserve user work and other units. Before editing an existing file in
  `WRITES:` (including dirty tracked files, pre-existing untracked git files,
  or non-git files), snapshot or diff its pre-unit state so a revert restores
  that exact pre-unit state instead of discarding user work.
- **Three attempts maximum per behavior unit.** Count one attempt each time a
  newly changed hypothesis fails the same check. Recover autonomously from
  local tool friction first (broken `PATH` shims via `/usr/bin/...` or
  `.venv/bin/...`, RTK elision via one raw rerun, and test isolation/mock
  checks) before counting a failed hypothesis. After the third failure, revert
  the failed attempt and stop: return the full 9-field Step 3 block with
  `VERDICT: FAIL`, `CHANGED: none`, `CHECKED`, `REJECTED` (all reverted
  hypotheses), `EVIDENCE`, `SCOPE`, and `NEXT` (one concrete changed plan). Do
  not retry the same hypothesis.
- Mechanical docs, formatting, or general drafting units normally need one
  pass. They also cap at three attempts; after three, revert the failed attempt
  and report the plan wrong.
- Record rejected attempts in the final report and in the `AI-Rejected:` commit
  trailer. Do not create a separate attempt ledger.

## Step 3 — Merge with code (Work Loop 5)

Merge and compare with scripts or structured checks where possible, not with
unverified model judgment. Spend reasoning only on steps that judge or decide.

- Verify mechanically that every completed unit stayed strictly inside its
  assigned `WRITES:` and never committed:
  - *`git worktree` waves:* verify each worktree's `HEAD`/ref did not move and
    its edits stay strictly inside its `WRITES:` relative to `HEAD`, apply only
    each `VERDICT: PASS` unit's `WRITES:` delta back to the primary working
    tree via deterministic patch/copy without `git commit` (discarding
    `FAIL`/`BLOCKED`/aborted worktrees), and remove temporary worktrees.
  - *Primary checkout (every git wave, including after worktree patch-back):*
    confirm `git rev-parse -q --verify HEAD || echo unborn` and branch/ref
    match the Step 1 baseline, and compare `git status --porcelain -uall`,
    `git diff --binary`, `git diff --cached --binary`, and pre-existing
    untracked content hashes outside `PASS` units' `WRITES:` against Step 1. In
    non-git workspaces, compare post-wave paths and content hashes outside
    `PASS` units' `WRITES:` against Step 1.
  - *Out-of-scope or un-reverted drift:* revert clean tracked files or remove
    newly created files outside `PASS` units' `WRITES:`; if `HEAD`/ref moved or
    any pre-existing dirty, untracked, or non-git file outside `PASS` units'
    `WRITES:` drifted, stop `BLOCKED` immediately without clobbering user work.
    Run the integration check after the merge — not just each unit's isolated
    check.
- Never redo a unit that already passed.
- Every delegated unit returns (and every failed or scope-blocked unit is
  routed back with) all nine fields of this canonical shape (writing `none` for
  unused fields):

```text
UNIT:     what this unit delivered
VERDICT:  PASS | FAIL | BLOCKED
REASON:   none on PASS; failed check or required path outside WRITES on FAIL/BLOCKED
CHANGED:  files created or edited within WRITES, or none
CHECKED:  exact CHECK command or rubric check, exit code / status, and result
REJECTED: failed hypotheses reverted, or none
EVIDENCE: key output lines or file:line references
SCOPE:    this unit's WRITES boundary verified
NEXT:     none on PASS; one concrete changed hypothesis or unit-graph change on FAIL/BLOCKED
```
- Keep passed units untouched. If the merge exposes a new dependency, add an
  edge and a unit; do not silently widen an old one. A passed unit whose inputs
  an edge changes is not redone: its output no longer satisfies the new input,
  so that unit's check is re-run against the new input; if it now fails, it
  returns through the block above with a fresh three-attempt budget for that
  new input, once per input change.

## Step 4 — Review the merged result (Work Loop 5)

Run self-review against `AGENTS.md` → Definition of Done and `review.md`'s
agreement engine (or the deliverable rubric and source/citation checks for
non-code work). Shared branches, merges, releases, and STOP triggers also
require a fresh independent review (`review.md`, never skipped); the
coordinator confirms read-only reviewers left the worktree unchanged, triages
findings via Question Zero and five-element refutation, re-runs touched checks
after every fix, and runs a fresh independent round until no `CRITICAL`/`HIGH`
(any age) and no `INTRODUCED MEDIUM` remain. Review against the unit cards and
the fixed check, not against the model's confidence.

## Step 5 — Gate by cost to undo (Work Loop 6)

Sort every remaining change by what it costs to undo (run `ship-check-contract`
for pre-merge or release `GO`/`NO-GO` readiness):

| Cost | Examples | Action |
|---|---|---|
| Cheap and contained | local test, docs, drafts, a single reversible edit | Keep after the check passes |
| Reversible but wide | shared files, generated artifacts, schema-compatible changes | Require hard evidence and a written rollback path |
| Irreversible | migrations, deletes, production data, external publishes, money, force pushes | Stop and wait for explicit user approval |

"Keep" here means keep in the working tree after the check passes — never
commit or push. Passing checks never authorize a commit or push; both require
the explicit approval `AGENTS.md` mandates. Confidence never overrides an
irreversible gate.

## Step 6 — Learn one rule (Work Loop 7)

When a non-obvious fix or multi-attempt recovery passes, write each verified,
durable invariant in its single home (`session-continuity-contract` retro).
Land tracked-file retro edits (CodeDNA headers, `RULES.md`, tests/scripts)
before final independent review and `ship-check-contract` — or if added
afterward, re-run touched checks, `codedna_check.py`, a fresh independent
review round, and `ship-check-contract` Stage E (`release-gate` / `Ship Packet`
refresh) whenever `ship-check-contract` already ran:

- CodeDNA `rules:` for a constraint that governs one commented source file;
- a project-owned `RULES.md` for a cross-file, workflow, editorial, or
  security-boundary invariant — skip `RULES.md` if no durable cross-file
  invariant was learned. It narrows the contract and never relaxes an approval
  gate;
- a CodeDNA `agent:` line (≤5 entries) on edited commented source files (never
  `.md`, `.json`, or plain text) for file-level session history;
- a deterministic test or script when the rule can be enforced mechanically;
- harness memory or the final report for temporary/user-local notes (never
  tracked repo files).

The contract and companions are read-only in an installed project; write there
only when contributing upstream to the contract source. `RULES.md` is a current
rulebook, not a ledger: one line per invariant with an owning path or test, no
dates or attempts. Keep each rule in one home; a file may state its local
consequence without copying the global text (for example, `RULES.md` says
"writes go through `repository/`"; a model file's `rules:` says "never import
the DB driver"). Remove a line in the same commit that makes it false. Git
remains the audit log; rejected attempts go in the final report and the
`AI-Rejected:` trailer.

## Step 7 — Stop and report (Work Loop 7)

Stop when:
- the check passes (and independent review clears when gated);
- two consecutive rounds yield no new evidence (the same checks fail for the
  same reason and no new hypothesis was tested);
- the 3-attempt / 3-remediation cap or **>80% context pressure** is reached; or
- the agreed time/token/tool-call budget runs out or an `AGENTS.md` hard gate
  is hit.

Report once with an honest status (`DONE`, `DONE_WITH_CONCERNS`, `BLOCKED`, or
`NEEDS_CONTEXT`):

```text
Changed:    files, deliverables, and behavior
Checked:    command, exit code, and result
Rejected:   failed attempts and why they were reverted
Approval:   irreversible or shared actions still waiting
Unverified: skips, residual risk, what remains, and what would settle it
```

Do not claim `DONE` while a check is unrun, failing, or unverified. When
pausing unfinished on a hard gate, retry/remediation cap, no-new-evidence stop,
budget cap, or `>80%` context pressure, emit a `session-continuity-contract`
`Handover Status:` packet populated from disk and command output. Carry the
four-line Compliance record from `AGENTS.md` (`Size`, `Skill`, `Commands`,
`Review`) in every non-trivial final report.

## Autonomous delegation (native subagents)

Multi-unit execution and verification run on the current harness's native
subagents. Route orchestration across the sibling skills by lifecycle phase:

| Situation | Skill / Role | Handoff rule |
|---|---|---|
| ≥2 independent units with disjoint `WRITES:` | `agent-teams-contract` → `builder` (`workspace-write`) | One unit card per `builder` (single model per unit); shared workspace when repo-local checks/caches are disjoint, separate `git worktree` (never a bare branch switch) when concurrent checks collide on repo-local build caches/artifacts, or isolated branch/worktree for sequential discardable experiments |
| Independent diff, flow, or spec/security/perf check | `agent-teams-contract` → `reviewer`, `review-finder`, `auditor` (`read-only`) | Fresh unshared contexts that never saw the build; coordinator confirms unchanged worktree; widen to a 3-model Model Panel on large, security-scoped, or release subjects |
| Pre-merge or release readiness (`GO` / `NO-GO`) | `ship-check-contract` → `builder` + `auditor` + `reviewer` | Runs docs, derived tests, parallel static audits + diff review, bounded remediation, and release-gate packet |
| Multi-unit tracking, resume, pause/cap handover, or step-7 retro | `session-continuity-contract` | Tracks active units in native step/todo or scratch (never repo ledgers), resumes verified disk/git state, emits handover packets on caps/gates, and routes invariants to CodeDNA `rules:` or `RULES.md` |

- **Fallback without an agent directory.** Where a harness exposes runtime
  subagents without an agent directory (or in project scope), dispatch fresh
  runtime workers prepending the bundled role body (`builder.md`, `auditor.md`,
  `reviewer.md`, `review-finder.md`, or inline fallback contracts) plus the
  unit card or brief. On single-session harnesses with zero subagent tools, run
  units sequentially inline; for gated work, run the full five-element +
  STOP-trigger audit inline and report `Review: unavailable (no subagent
  runner; inline five-element review completed)` without faking independence
  (or `Review: not required (small or local, no STOP trigger)` when ungated).
- **No mid-flow stalls.** Re-split `BLOCKED` units and run bounded fix →
  re-verify rounds (max 3 remediation rounds) autonomously; stop only on
  passing checks with zero blockers, two rounds without new evidence, >80%
  context or budget cap (emitting a `session-continuity-contract` handover
  packet), or an `AGENTS.md` hard gate.

## Anti-patterns

- Retrying the same failed hypothesis a fourth time, or leaving a failed third
  attempt un-reverted.
- Running units in parallel because they share no variable, while they write
  the same file, collide on repo-local build caches in a shared workspace (or
  switch branches in one checkout), or share global caches, ports, or external
  state.
- Editing outside `WRITES:` instead of returning `VERDICT: BLOCKED`, or
  guessing an unbounded write set on an incomplete card.
- Merging with "looks right" instead of a mechanical boundary and integration
  check.
- Redoing a passed unit because the merge failed elsewhere.
- Sending a failure without a check, evidence, bounded scope, or next step.
- Writing a second history or attempt ledger beside CodeDNA and git; a current
  project rulebook is not a ledger.
- Treating "approve the final step" as permission for an irreversible step now.
- Pausing on >80% context pressure, a retry cap, or a hard gate without a
  verified handover packet.
- Calling a task `DONE` because the model is confident, not because the check
  passed.
