# The Loop

Companion to `AGENTS.md` → The Work Loop. This file is the unit-level method
for multi-unit, risky, or long-running work — engineering or general
deliverables (docs, research, analysis, specs). `AGENTS.md` stays authoritative,
including Precedence, approval gates, and the Commit rule. Step 0 covers Work
Loop 1; Steps 1–2 cover 2–4; Work Loop step 5 Merge, then review is Steps 3–4;
Steps 5–7 cover 6–7.

Adapted from the Karpathy-style loop gist: make one change, measure it against a
fixed check, keep it if it passes, revert it if it does not. This version keeps
the graph, bounded retries, failure return, and a current project `RULES.md`
rulebook for cross-file invariants. Git is the audit log; attempts are reported,
not kept as a second ledger.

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

Read the files or source material you will touch first (including
CodeDNA headers and tests for code), then cut the task into the smallest
independent units. Every unit carries one card:

```text
UNIT:    what this unit delivers
INPUT:   files, data, or decisions it reads
OUTPUT:  the artifact or observable result it produces
CHECK:   the fixed command or rubric that proves the output
FAILURE: the named state that means this unit did not pass
WRITES:  the paths this unit may change
```

- One job per unit. If a unit needs two checks, it is usually two units.
- Draw an edge only when one unit reads another unit's output.
- Run units in parallel only when their write sets are disjoint and their checks
  are independent. "No shared variable" is not enough: shared files, generated
  artifacts, caches, and external state are edges too.
- A small task is one unit. Do not manufacture a graph for ceremony.
- Reuse existing code, templates, or prior work before adding a unit.
- Use an isolated context or worktree only for a unit that is independent and
  has a disjoint write set; never isolate a unit that shares files or state.

## Step 2 — Run one unit (Work Loop 4)

For each unit: make one change, run its fixed check, keep it if it passes, revert
it if it does not.

- Keep the change inside the unit's write set. If completing the unit requires
  editing any path outside `WRITES:`, stop without partial edits and return
  `VERDICT: BLOCKED` naming the missing paths so the coordinator re-scopes or
  adds a prerequisite unit.
- Revert only this unit's change; preserve user work and other units. When a
  file in `WRITES` already holds user edits, snapshot or diff its pre-unit state
  before editing so a revert restores that exact pre-unit state instead of
  discarding user work.
- **Three attempts maximum per behavior unit.** Count one attempt each time a
  newly changed hypothesis fails the same check. Recover autonomously from local
  tool friction first (e.g., broken `PATH` shims via `/usr/bin/...` or
  `.venv/bin/...`, RTK elision via one raw rerun, and test isolation/mock
  checks) before counting a failed hypothesis. After the third failure, stop:
  report `UNIT`, `VERDICT: FAIL`, `REASON`, `EVIDENCE`, and the proposed new
  plan. Do not retry the same hypothesis.
- Mechanical docs, formatting, or general drafting units normally need one pass.
  They also cap at three attempts; after three, report the plan wrong.
- Record rejected attempts in the final report and in the `AI-Rejected:` commit
  trailer. Do not create a separate attempt ledger.

## Step 3 — Merge with code (Work Loop 5)

Merge and compare with scripts or structured checks where possible, not with
unverified model judgment. Spend reasoning only on steps that judge or decide.

- Verify mechanically (`git status --porcelain -uall`, `git diff --name-only`)
  that every completed unit stayed strictly inside its assigned `WRITES:`, then
  re-run the integration check after the merge, not just each unit's check.
- Never redo a unit that already passed.
- Send a failed or scope-blocked unit back with this exact shape:

```text
UNIT:    ...
VERDICT: FAIL | BLOCKED
REASON:  the check that failed or the required path outside WRITES
EVIDENCE: command, exit code, output, or line reference
SCOPE:   this unit's files only
NEXT:    one concrete changed hypothesis, or a unit-graph change
```

- Keep passed units untouched. If the merge exposes a new dependency, add an
  edge and a unit; do not silently widen an old one. A passed unit whose inputs
  an edge changes is not redone: its output no longer satisfies the new input,
  so that unit's check is re-run against the new input; if it now fails, it
  returns through the failure shape above with a fresh three-attempt budget
  for that new input, once per input change.

## Step 4 — Review the merged result (Work Loop 5)

Run the self-review in `AGENTS.md` → Definition of Done (or the deliverable
rubric and accuracy checks for non-code work). A shared branch, a merge, or a
STOP trigger also gets the independent review. Review against the unit cards and
the check, not against the model's confidence.

## Step 5 — Gate by cost to undo (Work Loop 6)

Sort every remaining change by what it costs to undo:

| Cost | Examples | Action |
|---|---|---|
| Cheap and contained | local test, docs, drafts, a single reversible edit | Keep after the check passes |
| Reversible but wide | shared files, generated artifacts, schema-compatible changes | Require hard evidence and a written rollback path |
| Irreversible | migrations, deletes, production data, external publishes, money, force pushes | Stop and wait for explicit user approval |

"Ship" here means keep in the working tree after the check passes, not commit or
push. Commit and push need the approval `AGENTS.md` already requires. Confidence
never overrides an irreversible gate.

## Step 6 — Learn one rule (Work Loop 7)

When a fix passes, write its cause in the right home:

- CodeDNA `rules:` for a constraint that governs one file;
- a project-owned `RULES.md` for a cross-file invariant: one that affects two
  or more files or a workflow/security boundary. It narrows the contract and
  never relaxes an approval gate;
- an `agent:` entry for session history;
- a test or script when the rule can be enforced mechanically.

The contract and companions are read-only in an installed project; write there
only when contributing upstream to the contract source. `RULES.md` is a current
rulebook, not a ledger: one line per invariant with an owning path or test, no
dates or attempts. Keep the rule in one home; a file may state its local
consequence but must not repeat the global text. For example, `RULES.md` says
"writes go through `repository/`"; a model file's `rules:` says "never import
the DB driver." That is a local consequence, not a copy. Remove a line in the
same commit that makes it false. Git remains the audit log; rejected attempts go
in the final report and the `AI-Rejected:` trailer.

## Step 7 — Stop and report (Work Loop 7)

Stop when the check passes, after two consecutive rounds with no new evidence,
or when the agreed time, token, or tool-call budget runs out. A round is one full
pass over the remaining units; "no new evidence" means the same checks fail for
the same reason and no new hypothesis was tested. Then report once:

```text
Changed:    files, deliverables, and behavior
Checked:    command, exit code, and result
Rejected:   failed attempts and why they were reverted
Approval:   irreversible or shared actions still waiting
Unverified: what remains, and what would settle it
```

Do not claim `DONE` while the check is unrun, failing, or unverified. Carry the
compliance record from `AGENTS.md` (`Size`, `Skill`, `Commands`, `Review`) in
the same report.

## Autonomous delegation (native subagents)

Multi-unit execution and verification run on the current harness's native
subagents. Route orchestration across the sibling skills by lifecycle phase:

| Situation | Skill / Role | Handoff rule |
|---|---|---|
| ≥2 independent units with disjoint `WRITES:` | `agent-teams-contract` → `builder` (`workspace-write`) | One unit card per `builder` (single model per unit); use shared workspace when checks/caches are disjoint, or an isolated branch/worktree when concurrent checks touch shared build artifacts or test risky hypotheses |
| Independent diff, flow, or spec/security/perf check | `agent-teams-contract` → `reviewer`, `review-finder`, `auditor` (`read-only`) | Fresh unshared contexts that never saw the build; widen to a 3-model Model Panel on large, security-scoped, or release subjects |
| Pre-merge or release readiness (`GO` / `NO-GO`) | `ship-check-contract` → `builder` + `auditor` + `reviewer` | Runs docs, derived tests, parallel static audits + diff review, bounded remediation, and release-gate packet |
| Multi-unit tracking, pause/cap handover, or step-7 retro | `session-continuity-contract` | Tracks active units in native todo/scratch (never repo ledgers), resumes verified git state, and routes invariants to CodeDNA `rules:` or `RULES.md` |

- **Fallback without an agent directory.** Where a harness exposes runtime
  subagents without an agent directory (or in project scope), dispatch fresh
  runtime workers carrying the role's instructions, access boundary, and brief.
- **No mid-flow stalls.** Re-split `BLOCKED` units and run bounded fix →
  re-verify rounds (max 3) autonomously; stop only on passing checks, two rounds
  without new evidence, budget/context cap (emitting a `session-continuity-contract`
  handover), or an `AGENTS.md` hard gate.

## Anti-patterns

- Retrying the same failed hypothesis a fourth time.
- Running units in parallel because they share no variable, while they write the
  same file.
- Merging with "looks right" instead of a script.
- Redoing a passed unit because the merge failed elsewhere.
- Sending a failure without a check, evidence, or bounded scope.
- Writing a second history or attempt ledger beside CodeDNA and git; a current
  project rulebook is not a ledger.
- Treating "approve the final step" as permission for an irreversible step now.
- Calling a task done because the model is confident, not because the check
  passed.
