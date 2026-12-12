# Code Review & Ship Gate

Load for independent reviews, security audits, or pre-ship checks.

## 1. Review Tiers

| Change | Required |
|---|---|
| Trivial | None; the author verifies the result |
| Standard / High-Risk | Author self-review: full diff, edge cases, tests covering observable behavior |
| Shared-branch merge, High-Risk refactor, Security STOP trigger, requested ship check | The above plus a fresh read-only `reviewer` (code) or `auditor` (security, release) that did not write the change |

## 2. Deterministic Diff Subject

Never review an empty `HEAD..HEAD` range. Compute the base explicitly:

```bash
DEFAULT_REF=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null || true)
BASE=$(git merge-base "${DEFAULT_REF:-origin/main}" HEAD 2>/dev/null \
  || git merge-base origin/main HEAD 2>/dev/null \
  || git merge-base main HEAD 2>/dev/null \
  || git merge-base origin/master HEAD 2>/dev/null \
  || git merge-base master HEAD 2>/dev/null \
  || echo 4b825dc642cb6eb9a060e54bf8d69288fbee4904)
```

Subject — all together: committed `git diff "$BASE"..HEAD` when `git rev-parse --verify HEAD` succeeds, plus staged, unstaged, and every task file from `git ls-files --others --exclude-standard`.

Edge cases:
- **Untracked-only change:** review that file list directly; `BASE` is irrelevant.
- **Shallow clone** (`git rev-parse --is-shallow-repository`): `merge-base` may be missing or truncated—bound at the graft (`git diff "$(git rev-list --max-parents=0 HEAD)"..HEAD`), state the bound, never fetch.
- **Unborn `HEAD`** (no commits yet): there is no committed range; the subject is staged plus untracked files only.
- **Detached `HEAD`:** infer no branch; use the remote default ref and state it.

## 3. Reviewer Brief

Every reviewer gets: the task goal and constraints (`RULES.md` included); the exact subject; each verification command with its observed output; the scope—correctness, security boundary, or release readiness; and the round number with what changed since.

## 4. Evidence-Backed Findings

No speculative or stylistic nits. One line per finding:

`[SEVERITY][AGE] file:line — defect | failure scenario | fix direction`

- **Severity:** `CRITICAL` | `HIGH` | `MEDIUM` | `LOW`
- **Age:** `INTRODUCED` (caused by this diff) | `PRE-EXISTING` (present before it)

## 5. Ship Gate & Severity Policy

| Severity | Age | Gate Impact | Action |
|---|---|---|---|
| `CRITICAL` / `HIGH` | Any | **BLOCK** | Fix and re-verify before ship |
| `MEDIUM` | `INTRODUCED` | **BLOCK** | Fix, or explicit user deferral with recorded reason |
| `MEDIUM` | `PRE-EXISTING` | **WARN** | Fix if trivial, else record in PR/commit body |
| `LOW` | Any | **PASS** | Optional; fix or note without blocking |

Three verdict vocabularies, one axis each—never mix them:

| Role | Verdict | Judges |
|---|---|---|
| `reviewer` | `APPROVE` \| `WARN` \| `BLOCK` | code quality of this diff |
| `auditor` | `GATE: GO` \| `GATE: NO-GO` | security and ship readiness |
| `builder` | `PASS` \| `FAIL` \| `BLOCKED` | unit completion; `BLOCKED` is scope, never quality |

Verdicts must match findings: `APPROVE` / `GATE: GO` with none, `WARN` with non-blocking only, `BLOCK` / `NO-GO` with at least one blocking. Write `None`, never an empty list.

## 6. Round Caps, Panels, Read-Only Honesty

- **Round cap:** at most **2 review-and-fix rounds** (3 for security-critical work), tests re-verified after each. At the cap: stop and escalate with residual risks.
- **Panel (optional):** only when requested or on high-stakes releases. One brief, one subject, three members from the harness's own model list—never a hardcoded provider. Each prompt is the agent body plus the brief, byte-identical across members; members share no session and see no other report. Run all three in one turn, then name every model used and any fallback.
- **Aggregating a panel:** merge findings into one list, dedupe on `file:line` plus mechanism, keep the highest severity and the strictest verdict; settle disputes by reproduction, never by majority. Agreement earns triage; disagreement is a lead, so a lone finding still gets the full evidence check and a member returning nothing usable is failed, not approved. Record dissent as residual risk. A panel is one round, not three.
- **Read-only honesty:** read-only is a tool restriction plus discipline, not a sandbox—shell stays for `git diff` and `git log`. Never modify files during review; per-harness gaps are in `HARNESSES.md`.
