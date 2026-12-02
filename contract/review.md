# Code Review and Independent Review

Executable detail behind `AGENTS.md` → Code Review Standards. The thin contract
keeps the gates; this file explains how to run them across code diffs as well
as specs, docs, and architecture reviews. Two separate passes: a defect-reading
pass never clears a change; only a fresh independent round does.

## Dimensions and selection

State selected dimensions, scope, and comparison baseline before investigating.
Omitted or bare "review this" defaults to correctness (plus security whenever a
STOP trigger surface is touched); "full", "all", or "audit" selects
correctness, performance, and security. Ask about an unknown named dimension
only when ambiguous and risky — never stall unattended review on an omitted
selection. Review working changes when present, else the repository. Follow
dependencies beyond changed lines and separate introduced defects from
pre-existing ones. Review and report; apply fixes only when asked.

| Dimension | Anchor |
|---|---|
| Correctness (core) | Agreements between participants across a boundary |
| Performance | Workload → resource demand → growth or contention → consequence |
| Security | Source → trust boundary → sink, with an attacker controlling the source |

One flow map serves all dimensions. Enter performance from the workload: work
triggered per operation, growth with load, contention or unbounded growth, and
observable consequence. Static reasoning is not measurement: settle layout and
performance claims on the running build in either direction against a baseline
built from `HEAD` in its own worktree. Report one root cause once (noting both
impacts when correctness and security overlap); keep tests separate per
dimension.

## Two passes, two jobs

| Pass | Author | Question | Owner |
|---|---|---|---|
| Self-review | writer of the change | "What is wrong with this code?" | the author |
| Independent review | fresh subagent that never saw the build | "Would this break or block what ships?" | a non-author |

Self-review fixes defects before handoff; independent review owns the verdict
(the writer never clears their own work). A one-line change that ships gets a
short round, never no round. A review that only faults or only approves fails.

## Self-review: the agreement engine

Review consequential agreements (between code modules, or across spec, doc, and
architecture boundaries), not isolated files. Worthwhile defects are
disagreements between participants that look reasonable alone: caller and
callee, producer and consumer, writer and later reader, branches that must end
in equal state, validator and sink.

**Map one flow** — inputs, paths, state owners, external dependencies, and
observable effects. For each agreement note participants, exchanged value or
effect, authority (who decides the real answer), identity and lifetime,
required relationship, evidence, and transition order.

**Establish an obligation** from a spec, documented contract, language/protocol
semantics, test, or necessary producer/consumer relationship — never from one
participant's implementation alone.

**Start where agreements break** — transformed or negotiated values, reassigned
identities, async work, persisted/reloaded state, and effects that must agree;
then inspect local arithmetic, boundaries, and error branches. Force two
commonly missed probes explicitly:
- *Authority reconciliation:* diverge requested from accepted/committed value,
  then find what still reads the request.
- *Identity correlation:* vary keys under overlap, reordering, removal, and
  reuse; complete two operations out of order.

**Force a violating execution** before promoting a suspicion: diverge values,
reorder completions, mutate identity between observation and use, inject
failure between effects, and test empty, exact-boundary, and adjacent-boundary
inputs. Confirm reachability. Absorption is not prevention — a cache or retry
hides a defect, and timing that usually resolves is a race. Rare still means
real: state who meets the trigger and how often.

### Diagnostic lenses

Overlapping detection tells, not a quota. Lenses 1 and 2 are missed most in
read-throughs; force them explicitly.

1. **Authority reconciliation** — a requested value is not an applied value.
   Follow validation, normalisation, negotiation, and commit; diverge effective
   answer from request and find stored state, UI, later calls, or logs still
   carrying the request. Reconcile before the first consequential use.
2. **Identity and correlation** — check key uniqueness, stability, and lifetime
   under overlap, reordering, removal, and reuse. Complete two operations out
   of order; remove one mid-flight and reuse its slot.
3. **Freshness and generations** — mark values captured before a yield, await,
   callback, timer, or lock release; check what changes before use and whether
   stale results are ignored, applied, or applied silently.
4. **Lifecycle and derived state** — compare construction, replacement,
   restoration, reset, failure, and termination paths; paths that must end in
   equivalent state are an agreement.
5. **Atomicity and partial failure** — split multi-effect operations at each
   failure/cancellation point; check partial state recovery and that success is
   not reported before effects are durable.
6. **Replay and effect cardinality** — trace retries, duplicates, and re-entry;
   compare guaranteed vs required effects (money, messages, shared totals) and
   check deduplication scope and lifetime.
7. **Composition and precedence** — trace merge, reduction, ordering, and
   dispatch; compare real overwrite/selection rules (including post-merge
   transforms) against intended authority.
8. **Bounds, units and accounting** — follow counts, lengths, offsets, and
   totals across transforms; check empty, boundary, overflow, and unit
   consistency between measurement and consumption.
9. **Framing and incremental processing** — compare logical item boundaries
   with read/write/iterator/callback boundaries; test split, combined, partial,
   and final items.
10. **Representation and information loss** — compare emitted distinctions with
    what consumers rely on; trace round-trips. Highest-frequency class: probe
    the nullish family (pending, absent, empty, zero, false, failed),
    field-set drift (producer drops a field and consumers degrade silently),
    and Unresolved values stored as resolved ones. A cast, `any`, non-null
    assertion, or suppressed warning at a boundary is a candidate, not a
    refutation.
11. **Ownership, completion and progress** — trace who may mutate, release,
    cancel, and complete; inspect exceptional exits and competing terminal
    paths for premature release, missing completion, deadlock, or post-transfer
    use.
12. **Decisions and dispatch** — enumerate states/inputs for consequential
    predicates; check overlapping, inverted, missing, and default branches,
    branch reachability, and handler startup.
13. **Verification and observability** — follow each step's failure for checks
    that cannot fail, wrong oracles, swallowed exceptions, skipped subjects,
    and undetected missing effects. If no observation breaks, the guarantee is
    decorative.

Deduplicate by violated agreement and root cause, never by file. Passing tests,
unfamiliar code, suspicious names, and missing tests warrant investigation;
none is a finding or refutation. Zero supported findings is valid.

### Refutation: the five elements

Promote a candidate only when all five hold:

1. **Expectation** — required behaviour, with evidence.
2. **Trigger** — a feasible execution (inputs, state, ordering permitted by the system).
3. **Defect** — concrete violated relationship, citing every participant.
4. **Impact** — an observable consequence and affected scope.
5. **Refutation** — strongest mechanism that would prevent or repair it, checked and found insufficient.

Hunt the refutation: enclosing guarantee, synchronisation, prior
reconciliation, intentional contract, excluding precondition, or different
owner. Drop when evidence defeats execution, obligation, or consequence; log
essential unknowns under "Unexamined areas and essential unknowns". No quota:
zero supported findings is valid; never call that "bug-free".

Security uses the same engine anchored on source → trust boundary → sink with
attacker-controlled source, plus one inverted rule: drop findings whose only
victim is the attacker on their own machine, account, tenant, or data unless a
shared boundary is crossed (such findings may still stand as correctness).
Static findings are not confirmed exploits.

### Finding report

```
Review scope:
Comparison baseline:
Selected dimensions:

[Severity] [Dimension] Concrete consequence
  Expectation:  required behaviour, and the evidence for it
  Trigger:      feasible preconditions and execution
  Defect:       the violated relationship
  Evidence:     source locations for EVERY participant
  Impact:       observable consequence and affected scope
  Refutation:   strongest counterargument checked, and why it fails
  Remedy:       minimal correction to the violated relationship
  Verification: what was executed versus established from source

Coverage:
Unexamined areas and essential unknowns:
```

Chat findings may use a concise one-line shape (or `caveman.md` when opted in);
the fields above are content, not decoration. Cite both sides of cross-boundary
defects. Report coverage as work performed (examined with/without findings,
N/A with reason, or unexamined with reason), note what is well built, and state
static-review limits.

Fan-out partitions complete flows, never files or taxonomy classes. Dispatch
one `review-finder` subagent per flow; each reads both sides of its agreements
and never edits the tree (confirm unchanged worktree afterward). Workers
splitting one flow use one named model so reports stay comparable; widening to
multiple models goes to every flow via the panel below, never half a flow.

## Independent review: the ship gate

**Selection and isolation.** The reviewer is a subagent of the harness you are
already running. Dispatch down this ladder without asking the user:

1. Installed `reviewer` (and `review-finder` per flow on multi-flow subjects)
   where the harness loads an agent directory.
2. Runtime or generic read-only subagent (`define_subagent`, `research`, or a
   read-only worker) where the harness has subagent tools without an agent
   directory or in project scope — pass the installed agent body if readable,
   else this file's five-element method, report shape, and read-only rule
   verbatim plus the brief.
3. The repository's recorded fallback, then a fresh session of the builder's
   family (`"Never review another family's work"` means prefer another family,
   never skip).
4. Single-session harnesses with zero subagent tools run the full five-element
   + STOP-trigger audit inline and report `Review: unavailable (no subagent
   runner; inline five-element review completed)` without faking independence.

A fresh subagent never saw the build, so it is independent; it shares more
blind spots than another family, and a run beats a skip. The repository ranks
reviewers; it cannot rule out a review. Name the actual reviewer and why it
replaced the preferred one.

Fresh means never a resume, fork, or builder context: the subagent
must not inherit the builder's beliefs. Dispatch with no edit/write/commit
capability, memory off, project/user instructions off where supported, and only
the brief below. An installed `reviewer` removes edit tools; Codex adds a read-only
sandbox, OpenCode/Kilo set `edit: deny`, Grok allows only its own read tool
ids, and Factory Droid takes a `tools` category or array. Grok fails open on
unknown tool ids (keeping the full toolset, re-arming `write_file`). Factory's
`read-only` omits `Execute`, so `git log`/`git diff` requires listing it. Shell
is unsandboxed outside Codex, so report which controls were enforced vs
instruction-only. Give only the mechanical range and usage model, never
suspected defects.

### Model panel

A panel buys blind-spot coverage cheaply: dispatch the same brief and subject
to several models at once. It applies to all three read-only subagents:
`reviewer` widens the ship verdict; `review-finder` widens each flow so
every flow still gets every model (partial-flow widening is not a panel);
`auditor` widens spec-drift, security, performance, or release-gate checks.

**Naming the models.** Read model IDs from the harness catalog (model picker or
`models` command). Pick one provider that the session can already reach and
pick three distinct models it prints — a name the catalog
does not serve is not a member. Do not hard-code a provider in shipped text:
whatever the catalog prints is dispatchable. Span two model families when the
provider serves them (swap one member out if all three would otherwise be one
family, and say the panel spans two families); when one family is served, pick
three distinct capability tiers.

Name each id as the catalog prints it: prefix included when it prints one, the
bare alias when it prints bare. When two providers print the same bare name,
qualify it with the provider prefix or drop that member and say which. When the
subagent tool constrains `Model` to fixed tier enums (`pro`, `flash`,
`flash_lite`, `inherit`), widen across distinct schema tiers instead of passing
an invalid string. If a member fails to launch, report it and how many ran; if
the provider serves fewer than three ids, widen on what it serves without
crossing endpoints and state panel size and every name dispatched.

**Dispatch.** Keep `model` unpinned in `reviewer`, `review-finder`, and
`auditor` (pinning collapses the panel). Dispatch three generic subagent calls
in one turn. Each member's prompt is that agent's full
definition body — read the installed file verbatim, or use this file's
five-element method, report block, and read-only rule when no file exists —
with the brief appended beneath. For `reviewer` the brief is the five parts
below; for `review-finder` it names the flow, baseline, and dimension; for
`auditor` it names mode, scope/baseline, specs, and usage model. Keep both
parts byte-identical across members and flows so differences measure the model,
not the prompt.

**Independence.** Members never see each other's reports and never share a
session, resume, or builder fork. Run all three in one turn, collect, then
triage; name every model used and any fallback.

**Reading the spread.** Agreement earns triage first; disagreement is a lead.
Give a lone member's finding the full five-element check, never a pass because
others stayed silent. Settle contradictions from code, not by counting votes. A
model that returns nothing usable is a failed member, not silent approval: name
it and rerun on another model.

**Cost.** A panel is one round, not three — one round number and one triage/fix
cycle. Run for large, security-scoped, or release subjects; a one-line change
still gets a single short round.

**Brief in five parts (in order, no steering):** two-sentence product summary
naming specs and trust boundaries; git-computed subject; usage model (who uses
which surface, when, and what stays serious however exotic the trigger); the
question "what would block or break this release" requiring INTRODUCED or
PRE-EXISTING plus a literal triggering sequence; and ranked findings
(`file:line`, claim, minimal change). Omit prior findings, suspected files, and
approval requests.

**When.** Before releases, deploying pushes, and after any fix a round found.
Review completed phases and test stages as they land; state phase split, review
cadence, task size, and unit count before building. Run phase reviews after
coordinator gates and docs checks. Advisory rounds clear nothing. Run full
applicable gates before final review, and rerun after fixes.

**Subject.** Compute deterministically from git: resolve `RELEASED` first
(explicit release tag/ref → `git merge-base HEAD '@{upstream}'` → `origin/HEAD`
/ `origin/main` / `origin/master` merge-base). Never run an unset
`$RELEASED..HEAD` (git parses `..HEAD` as empty `HEAD..HEAD`). Run
`git log --oneline "$RELEASED..HEAD"`, `git diff "$RELEASED...HEAD" --stat`,
and `git status --porcelain -uall` (if `HEAD` equals `RELEASED`, review
`git diff HEAD` + untracked files). Exclude generated/scratch noise and list
exclusions under `Coverage:`. Before the first release (no base ref), review
full history from git's empty tree (`git log --oneline HEAD`,
`git diff --stat $(git hash-object -t tree /dev/null)..HEAD`), marking all
findings INTRODUCED. Later rounds cover commits since the prior round with
earlier commits as context. Never narrow by hand: split oversized subjects into
stages by commits, or by surface when it does not.
Split by contiguous commits or by complete area covering every changed file.
Keep suspected defects out of the brief; give generated docs as context, not
subject.

**Run and verify the round.** Supply only mechanical range and usage model.
Short clean rounds and unreadable-subject rounds fail: require examined files
and ranges, expected behavior, and why it holds, then verify against the
subject yourself. Findings and severity labels are claims; verify triggers in
code and usage model. Keep briefs/reports outside the repo in a still checkout;
a deploying push closes the round.

### Triage — mandatory before acting

**Question zero, in one sentence: what actually goes wrong for the person?**
If it does not sound bad read aloud, there is nothing to fix. The reviewer's
label is part of its claim. Weigh frequency before fixing: a rare precondition
is Low, except when it crosses a line the person cares about — another tenant's
data, private data on a public surface, disappearing work, a lost write, an
unapproved or stopped irreversible external write, or anonymous access to a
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
is a description, not a vulnerability. Settle layout and performance claims on
the running build against a baseline built from `HEAD` in its own worktree.
Accepting a finding is legitimate. A fix that did not need to happen is itself
a defect: run its regression test before the fix; if it passes, revert the fix
and keep the assertion. Prefer removing the rare case to supporting it. Check
whether the fix replaces or adds machinery, and document each stated limit
where assumptions live. Scope who-decided writes by participant and item, never
current row state. Search every doc when a shared state changes; repair drifted
pairs by copying the right sentence, never writing a third version.

### Stopping rule and recording

Stop at **no INTRODUCED finding above Low and no High or Critical of any age**
— severity after triage, not the reviewer's label. Fix High and Critical
regardless of age. An introduced Low goes to the owner's list with its round
number, opens no round, and gets fixed only in a batch that already needs one
(which then opens a round).

If one mechanism draws findings two rounds running, stop patching: cut it, or
redesign once in writing only if it removes machinery. No third design; take cut
or pause to the owner. Budget a fix commit's own round in ingest, queue, and
concurrency code.

Rerun the tests a fix touches yourself after every fix. Verify each finding and
its INTRODUCED label against the released text. Record each round's finding
count and outcomes (confirmed, disproved, fixed, accepted with reason) in the
PR body or commit message, plus deferral reason and revisit trigger for
pre-existing findings. Number rounds in one sequence per repository and cite
the number wherever the outcome lands. A clean round came from a fresh reviewer
given only the mechanical range, with nothing fixed after it.

## Compliance record

Report `Review:` as an independent verdict only after this gate holds;
otherwise state why (not required for a small or local change with no STOP
trigger, or unavailable with the reason). Never report a verdict from a round
whose findings or fixes you did not verify.
