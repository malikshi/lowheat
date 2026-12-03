# Code Review and Independent Review

Executable detail behind `AGENTS.md` → Code Review Standards for code diffs,
specs, docs, and architecture reviews. Two passes: a defect-reading pass never
clears a change; only a fresh independent round does.

## Dimensions and selection

State selected dimensions, scope, and comparison baseline before investigating.
Omitted or bare "review this" defaults to correctness (plus security on any
STOP trigger surface); "full", "all", or "audit" selects all three. Ask about
an unknown named dimension only when ambiguous and risky — never stall
unattended review on an omitted selection. Use the requested scope first; else
working changes, else the repository. Follow dependencies beyond changed lines
and separate introduced defects from pre-existing ones. Review and report; fix
only when asked.

| Dimension | Anchor |
|---|---|
| Correctness (core) | Agreements between participants across a boundary |
| Performance | Workload → resource demand → growth or contention → consequence |
| Security | Source → trust boundary → sink, with an attacker controlling the source |

One flow map serves all dimensions. On non-code deliverables (specs, docs,
research, architecture), correctness checks claims vs sources, cross-section
contradictions, handoff obligations, and schemas; mark performance/security
`Not applicable` with reason unless runtime, policy, or secret surfaces apply.
Static reasoning is not measurement: settle layout/performance claims on the
running build (both directions) against a `HEAD` worktree baseline. Report one
root cause once (noting both impacts on correctness+security overlap); keep
tests separate per dimension.

## Two passes, two jobs

| Pass | Author | Question | Owner |
|---|---|---|---|
| Self-review | writer of the change | "What is wrong with this change?" | the author |
| Independent review | fresh subagent that never saw the build | "Would this break or block what ships?" | a non-author |

Self-review fixes defects before handoff; independent review owns the verdict
(the writer never clears their own work). A one-line change that ships gets a
short round, never no round. A review that only faults or only approves fails.

## Self-review: the agreement engine

Review consequential agreements across module, spec, doc, and architecture
boundaries — not isolated files. Real defects are disagreements between
participants that look reasonable alone: caller/callee, producer/consumer,
writer/reader, validator/sink, spec/implementation, or branches that must reach
equal state.

- **Map one flow:** inputs, paths, state owners, external dependencies, cited
  sources, and observable effects. Per agreement note participants, exchanged
  value/effect, authority (who decides), identity/lifetime, required relation,
  evidence, and transition order.
- **Establish obligations** from specs, contracts, language/protocol semantics,
  tests, or necessary producer/consumer relations — never one participant alone.
- **Start where agreements break:** negotiated/transformed values, reassigned
  identities, async work, persisted/reloaded state, and multi-effect invariants;
  then inspect local decisions, arithmetic, boundaries, and error branches.
  Force Diagnostic Lenses 1 and 2 explicitly: agents miss them at the look, not
  the fix.
- **Force a violating execution** before promoting a suspicion: diverge
  requested vs applied values, reorder concurrent completions, mutate identity
  between observation and use, inject failure between effects, test empty and
  boundary inputs (or conflicting clauses against concrete scenarios on
  docs/specs). Confirm reachability. Absorption is not prevention (a cache or
  retry hides a bug; timing that usually resolves is a race). Rare still means
  real: state who meets the trigger and how often.

### Diagnostic lenses

Overlapping tells, not a quota. Force lenses 1 and 2 explicitly.

1. **Authority reconciliation** — requested ≠ applied. Follow validation,
   normalisation, negotiation, and commit; diverge effective answer from
   request and find state, UI, calls, or logs still using the request.
   Reconcile before first consequential use.
2. **Identity and correlation** — verify key uniqueness, stability, and
   lifetime under overlap, reordering, removal, and reuse; complete two
   operations out of order and reuse a removed slot mid-flight.
3. **Freshness and generations** — track values captured across yields, awaits,
   callbacks, timers, or lock releases; check whether stale results are ignored
   or silently applied.
4. **Lifecycle and derived state** — compare construction, replacement, reset,
   restoration, failure, and termination paths that must end in equal state.
5. **Atomicity and partial failure** — split multi-effect work at every
   failure/cancellation point; check recovery and that success is not reported
   before durability.
6. **Replay and effect cardinality** — trace retries, duplicates, and re-entry
   against required effects (money, messages, totals) and dedup scope.
7. **Composition and precedence** — trace merge, reduction, ordering, and
   dispatch (including post-merge transforms) against intended authority.
8. **Bounds, units and accounting** — follow counts, lengths, offsets, and
   totals across transforms at empty, boundary, overflow, and unit edges.
9. **Framing and incremental processing** — compare logical item boundaries
   with read/write/iterator/callback boundaries on split, combined, partial,
   and final items.
10. **Representation and information loss** — compare emitted distinctions with
    consumer assumptions across round-trips. Highest-frequency class: probe the
    nullish family (pending, absent, empty, zero, false, failed) and field-set
    drift (producer drops a field and consumers degrade silently). Unresolved
    values stored as resolved ones are a common defect; casts, `any`, non-null
    assertions, or suppressed warnings at a boundary are candidates, not
    refutations.
11. **Ownership, completion and progress** — trace mutation, release, cancel,
    and completion across exceptional and competing terminal paths for
    premature release, missing completion, deadlock, or post-transfer use.
12. **Decisions and dispatch** — enumerate states/inputs for consequential
    predicates; check overlapping, inverted, missing, unreachable, and default
    branches, and handler startup.
13. **Verification and observability** — follow failures for checks that cannot
    fail, wrong oracles, swallowed exceptions, skipped subjects, and undetected
    missing effects. If no observation breaks, the guarantee is decorative.

On **specs, docs, and workflows**, also check contradictory clauses across
sections, silently dropped obligations at handoffs, broken cross-references or
schemas, and unverified claims stated as settled fact.

Deduplicate by violated agreement and root cause, never by file. Passing tests,
unfamiliar code, suspicious names, and missing tests warrant investigation;
none is a finding or refutation.

### Refutation: the five elements

Promote a candidate only when all five hold:

1. **Expectation** — required behaviour, with evidence.
2. **Trigger** — feasible execution (inputs, state, ordering permitted by the system).
3. **Defect** — concrete violated relationship, citing every participant.
4. **Impact** — observable consequence and affected scope.
5. **Refutation** — strongest preventing/repairing mechanism, checked and found insufficient.

Hunt the refutation: enclosing guarantee, synchronisation, prior
reconciliation, intentional contract, excluding precondition, or different
owner. Resolve every candidate as **Keep** (all five hold), **Drop** (evidence
defeats execution, obligation, or consequence), or **Unresolved** (essential
fact unknown — list under `Coverage:` → `Not examined / essential unknowns`,
never as a finding). No quota: zero supported findings is valid; say "no
supported findings in the examined scope", never "bug-free".

Security uses the same engine on source → trust boundary → sink with an
attacker-controlled source, plus one rule: drop security findings whose only
victim is the attacker on their own machine, account, tenant, or data unless a
shared boundary is crossed. Never import that filter into correctness — a
correctness bug harming its own caller is still real. Static findings are not
confirmed exploits.

### Finding report

```text
Review scope:
Comparison baseline:
Selected dimensions:
Read-only controls:  <enforced sandbox | tool allowlist | instruction-only shell>

[Severity] [Dimension] [INTRODUCED|PRE-EXISTING] Concrete consequence
  Expectation:  required behaviour, and the evidence for it
  Trigger:      feasible preconditions and execution
  Defect:       the violated relationship
  Evidence:     file:line (or exact section) for EVERY participant
  Impact:       observable consequence and affected scope
  Refutation:   strongest counterargument checked, and why it fails
  Remedy:       minimal correction to the violated relationship
  Verification: what was executed versus established from source

Coverage:
  Examined (with/without findings):
  Not applicable (reason):
  Not examined / essential unknowns (reason):
```

Include `Read-only controls:` on every read-only subagent or independent round
(omit on inline self-reviews). Chat findings may use a concise one-line shape
(or `caveman.md` when opted in); these fields are content, not decoration. Cite
both sides of cross-boundary defects, note what is well built, and state
static-review limits.

### Fan-out by flow

Partition complete flows or document/spec slices, never files or taxonomy
classes. Dispatch one `review-finder` per flow; allow overlapping reads of
shared authorities so neither worker holds half a contract, and have the
coordinator confirm an unchanged worktree afterward. Workers splitting one review use one named model
so reports stay comparable; multi-model widening goes to every flow via
`### Model panel`, never half a flow.

## Independent review: the ship gate

### Selection and isolation

The reviewer is a subagent of the harness you are already running. Dispatch
down this ladder without asking the user:

1. Use the installed `reviewer` (and `review-finder` per flow on multi-flow
   subjects) where the harness loads an agent directory.
2. Runtime or generic read-only subagent (`define_subagent`, `research`, or a
   read-only worker) without an agent directory or in project scope — pass the
   installed agent body if readable, else this file's five-element method,
   report shape, and read-only rule verbatim plus the brief.
3. The repository's recorded fallback, then a fresh session of the builder's
   family (`"Never review your own family's work"` means prefer another family,
   never skip).
4. Single-session harnesses with zero subagent tools run the full five-element
   + STOP-trigger audit inline and report `Review: unavailable (no subagent
   runner; inline five-element review completed)` without faking independence.

A fresh subagent never saw the build, so it is independent; it shares more
blind spots than another family, and a run beats a skip. The repository ranks
reviewers; it cannot rule out a review. Name the actual reviewer and why it
replaced the preferred one.

**Context firewall and read-only enforcement.** Fresh means never a resume,
fork, or builder context: the subagent must not inherit the builder's beliefs.
Dispatch without edit/write/commit tools, memory off, project/user instructions
off where supported, and only the brief below — never suspected defects,
builder rationalizations, or approval requests. Installed read-only roles
(`reviewer`, `review-finder`, `auditor`) strip edit tools per harness: Codex
enforces `sandbox_mode = "read-only"`; Claude Code, Command Code, and Gemini
CLI drop edit tools; OpenCode/Kilo set `edit: deny`; Grok lists its own read
tool ids + `disallowedTools` (unknown ids fail open); Factory Droid lists
`Execute` in a `tools:` array since its `read-only` category omits shell. Shell
stays unsandboxed outside Codex, so every read-only agent reports
`Read-only controls:` and the coordinator confirms an unchanged worktree
afterward.

### When, subject, and brief

**When.** Mandatory before releases, deploying pushes, merges/shared branches,
STOP triggers, and after every fix a round found. Run full applicable gates
before final review and rerun after fixes. For multi-phase or large work, state
phase split, review cadence, task size, and unit count before building; review
completed phases after coordinator gates and docs checks. Advisory rounds clear
nothing.

**Subject.** Compute deterministically from git — never an unset
`$RELEASED..HEAD` (git parses `..HEAD` as empty `HEAD..HEAD`). Resolve `BASE`
first (explicit release ref, else upstream/default merge-base, else empty tree
before the first release):

```bash
if [ -n "${RELEASED:-}" ]; then
  BASE=$(git merge-base HEAD "$RELEASED") || exit 1
else
  BASE=$(git merge-base HEAD '@{upstream}' 2>/dev/null || git merge-base HEAD origin/HEAD 2>/dev/null || git merge-base HEAD origin/main 2>/dev/null || git merge-base HEAD origin/master 2>/dev/null || git hash-object -t tree /dev/null)
fi
git log --oneline "$BASE..HEAD"
git diff "$BASE..HEAD" --stat
git diff HEAD --stat
git status --porcelain -uall
```

When `HEAD` equals `BASE`, review `git diff HEAD` + untracked files. Before
the first release (empty-tree `BASE`), mark all findings `INTRODUCED`. Outside git, list exact artifact and binding spec/goal
paths. Exclude generated/scratch noise under `Coverage:` and pass generated
docs as context, not subject. Later rounds cover commits since the prior round
with earlier commits as context. Never narrow by hand: Split by contiguous
commits or by complete area or surface covering every changed file when commits
do not separate cleanly.

**Brief in five parts (in order, no steering):**
1. Two-sentence product/deliverable summary naming binding specs and trust
   boundaries.
2. Mechanical git-computed subject (or target artifact paths outside git), with
   earlier range as context on later rounds.
3. Usage model: who uses which surface, when, and what stays serious however
   exotic the trigger (plus what does not block).
4. Question: "What would block or break this release or handoff?" requiring
   `INTRODUCED` or `PRE-EXISTING` plus a literal triggering sequence.
5. Output shape: ranked five-element findings (`file:line` for every
   participant, minimal remedy), `Read-only controls:`, and `Coverage:` —
   terse, no praise. Omit prior findings, suspected files, design arguments,
   and approval requests.

**Run and verify the round.** Keep briefs/reports outside the repo and keep the
checkout still during the round (use a worktree if building concurrently); a
deploying push closes the round. Short clean rounds and unreadable-subject
rounds fail (reject terse "looks good" or refused reads like "blocked by
policy" with zero successful reads). Require examined files/ranges, expected
behavior, and why it holds, then verify claims, `file:line`, and `INTRODUCED`
status yourself. Read a clean round's argument too: code cited as proof of
safety can expose the same defect one surface over.

### Model panel

A panel widens blind-spot coverage by dispatching the same brief and subject to
several models at once across all three read-only subagents: `reviewer` widens
the ship verdict; `review-finder` widens each flow so every flow still gets
every model (partial-flow widening is not a panel); `auditor` widens
spec-drift, security, performance, or release-gate checks.

**Naming the models.** Read model IDs from the harness catalog (model picker or
`models` command). Pick one provider that the session can already reach and
pick three distinct models it prints — a name the catalog does not serve is not
a member. Do not hard-code a provider in shipped text: whatever the catalog
prints is dispatchable. Span two model families when served (swap one member
out if all three would otherwise be one family, and say the panel spans two
families); when one family is served, pick three distinct capability tiers.

Name each id as the catalog prints it: prefix included when it prints one, the
bare alias when it prints bare. When two providers print the same bare name,
qualify it with the provider prefix or drop that member and say which. When the
subagent tool constrains `Model` to fixed tier enums (`pro`, `flash`,
`flash_lite`, `inherit`), widen across distinct schema tiers instead of passing
an invalid string. Report failed launches and how many ran; if the provider
serves fewer than three ids, widen on what it serves without crossing endpoints
and state panel size and every name dispatched.

**Dispatch.** Keep `model` unpinned in `reviewer`, `review-finder`, and
`auditor` (pinning collapses the panel). Dispatch three isolated subagent calls
in one turn — via the installed role with per-run model overrides where
supported, or generic/runtime read-only workers carrying that agent's full
definition body (read verbatim, or use this file's five-element method, report
block, and read-only rule if none exists) — with the brief appended beneath.
For `reviewer` use the five parts above; for `review-finder` it names the flow,
baseline, and dimension; for `auditor` it names mode, scope/baseline, specs,
and usage model. Keep both parts byte-identical across members and flows so
differences measure the model, not the prompt.

**Independence & spread.** Members never see each other's reports and never
share a session, resume, or builder fork. Run all three in one turn, collect,
triage, and name every model used and any fallback. Agreement earns triage
first; disagreement is a lead. Give a lone finding the full five-element check,
never a pass because others stayed silent. Settle contradictions from code, not
by counting votes. A model that returns nothing usable is a failed member, not
silent approval: name it and rerun on another model.

**Cost.** A panel is one round, not three — one round number and one triage/fix
cycle. Use for large, security-scoped, or release subjects; a one-line change
still gets a single short round.

### Triage — mandatory before acting

**Question zero, in one sentence: what actually goes wrong for the person?**
If it does not sound bad read aloud, there is nothing to fix. The reviewer's
severity label is part of its claim. A rare precondition (concurrent edits/views
on one item, transient environment failure, sub-second double-action, mid-run
deletion/restart, unreleased-build state, unsupported viewport) is `LOW` unless
it crosses a line the person cares about — another tenant's data, private data
on a public surface, disappearing work, a lost write, an irreversible external
write the user did not approve or had cancelled, or anonymous access to a
member capability. A stated limit stopping loudly with visible, repairable
state is safe; a silent wrong result is not. Record harm, who meets it, how
often, and the line crossed; rank by what it costs this product, not list order
or reviewer label. When findings cluster, check for one false premise
underneath first.

1. **Exact sequence** — literal steps, not "an attacker could".
2. **Permitted execution** — does this system allow the sequence?
3. **Actor and motive** — who does it and why? Someone already holding the
   owner's session on the owner's screen already had the screen.

An attacker finding must grant a capability they lack in that position; else it
is a description, not a vulnerability. Settle layout/performance claims on the
running build against a `HEAD` worktree baseline. Accepting a confirmed finding
is legitimate. A fix that did not need to happen is itself a defect: run its
regression test before the fix; if it passes, revert the fix and keep the
assertion. Prefer removing the rare case to supporting it. Check whether a fix
replaces or adds machinery, and document stated limits where assumptions live.
Scope state-repair writes by subject/item identity rather than mutable row
state (which skips rows another actor already changed). Search every doc when a
shared state changes; repair drifted pairs by copying the right sentence, never
writing a third version.

### Stopping rule and recording

Post-triage severity (never the reviewer's raw label) governs action:

| Level | `INTRODUCED` | `PRE-EXISTING` |
|---|---|---|
| `CRITICAL` | **Blocks** — fix before ship | **Blocks** — fix before ship |
| `HIGH` | **Blocks** — fix before ship | **Blocks** — fix before ship |
| `MEDIUM` | **Blocks** — fix before ship | Defer with reason + revisit trigger |
| `LOW` | Record with round number; batch only if another round runs | Defer with reason + revisit trigger |

Stop at **no INTRODUCED finding above Low and no High or Critical of any age**.
An introduced `LOW` goes to the owner's list with its round number and opens no
round; fixing it later in a batch opens a fresh round like any other edit.

**Loop and redesign caps:**
- Two consecutive rounds faulting one mechanism → stop patching: cut it, or
  redesign once in writing only if it removes machinery. No third design; take
  cut or pause to the owner.
- Stop and emit a handover packet (`session-continuity-contract`) after **3
  remediation rounds**, **2 rounds without new evidence**, or **>80% context
  pressure**.
- In stateful ingest, queue, and concurrency code, fixes often expose adjacent
  races — budget an extra round for the fix commit itself.

Rerun the tests a fix touches yourself after every fix (or rubric/source checks
on non-code deliverables). Verify each finding and its `INTRODUCED` label
against the released text (`git show <base>:<file>`). Record each round's
finding count and outcomes (confirmed, disproved, fixed, accepted/deferred with
reason and revisit trigger) in the report, PR body, or commit message. Number
rounds in one sequence per repository and cite the number wherever the outcome
lands. A clean round came from a fresh reviewer given only the mechanical
range, with nothing fixed after it.

## Compliance record

Report `Review:` as an independent verdict only after this gate holds;
otherwise state why (not required for a small or local change with no STOP
trigger, or unavailable with the reason). Never report a verdict from a round
whose findings or fixes you did not verify.
