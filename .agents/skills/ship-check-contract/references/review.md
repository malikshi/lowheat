# Code Review & Ship Gate

Load for independent reviews, security audits, or pre-ship checks.

## 1. Review Tiers

| Change | Required |
|---|---|
| Trivial | None; the author verifies the result |
| Standard / High-Risk | Author self-review: full diff, edge cases, tests covering observable behavior |
| Security STOP trigger | The above plus a fresh read-only `auditor` that did not write the change |
| Any other High-Risk change, shared-branch merge, requested ship check | The above plus a fresh read-only `reviewer` that did not write the change |

## 2. Deterministic Diff Subject

Never review an empty `HEAD..HEAD` range: compute `BASE` explicitly; if it equals `HEAD`, require an explicit base.

```bash
DEFAULT_REF=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null || true)
BASE=$(git merge-base "${DEFAULT_REF:-origin/main}" HEAD 2>/dev/null \
  || git merge-base origin/main HEAD 2>/dev/null \
  || git merge-base main HEAD 2>/dev/null \
  || git merge-base origin/master HEAD 2>/dev/null \
  || git merge-base master HEAD 2>/dev/null \
  || echo 4b825dc642cb6eb9a060e54bf8d69288fbee4904)
```

Subject — all together:
- Committed: `git diff "$BASE"..HEAD`, only when `git rev-parse --verify HEAD` succeeds.
- Staged: `git diff --cached`. Unstaged: `git diff`.
- Untracked: every task file in `git ls-files --others --exclude-standard`.

Edge cases:
- **Untracked-only change:** review that file list directly; `BASE` is irrelevant.
- **Shallow clone** (`git rev-parse --is-shallow-repository` prints `true`): `merge-base` may be missing or truncated. Bound the subject at one graft instead (`git diff "$(git rev-list --max-parents=0 HEAD | tail -1)"..HEAD`), state the bound and omissions, and do not fetch—reviewers mutate no refs.
- **Unborn `HEAD`** (no commits yet): there is no committed range; the subject is staged plus untracked files only.
- **Detached `HEAD`:** there is no local branch to infer; use the remote default ref and state which base you used.

## 3. Reviewer Brief

Every reviewer gets:
1. Task goal and constraints (including project `RULES.md` if present).
2. Exact diff range / changed files.
3. Verification commands run and their observed outputs.
4. Review scope: general correctness, security boundary, or release readiness.
5. Round number and what changed since the previous round.

## 4. Evidence-Backed Findings

No speculative or stylistic nits. One line per finding:

`[SEVERITY][AGE] file:line — defect | failure scenario | fix direction`

- **Severity:** `CRITICAL` | `HIGH` | `MEDIUM` | `LOW`
- **Age:** `INTRODUCED` (caused by this change) | `PRE-EXISTING` (already present before this diff)

## 5. Ship Gate & Severity Policy

| Severity | Age | Gate Impact | Action |
|---|---|---|---|
| `CRITICAL` / `HIGH` | Any | **BLOCK** | Fix and re-verify before ship |
| `MEDIUM` | `INTRODUCED` | **BLOCK** | Fix, or explicit user deferral with recorded reason |
| `MEDIUM` | `PRE-EXISTING` | **WARN** | Fix if trivial, else record in PR/commit body |
| `LOW` | Any | **WARN** | Optional; fix or note without blocking |

Three verdict vocabularies, one axis each—never mixed:

| Role | Verdict | Judges |
|---|---|---|
| `reviewer` | `APPROVE` \| `WARN` \| `BLOCK` | code quality of this diff |
| `auditor` | `GATE: GO` \| `GATE: NO-GO` | security and ship readiness |
| `builder` | `PASS` \| `FAIL` \| `BLOCKED` | unit completion; `BLOCKED` is scope, never quality |

Verdicts must match the findings: `APPROVE` -> no findings; `WARN` -> no blocking, at least one non-blocking; `BLOCK` / `GATE: NO-GO` -> at least one blocking; `GATE: GO` -> no blocking. Write `None` rather than dropping an empty list.

## 6. Round Caps, Panels, Read-Only Honesty

- **Round cap:** at most **2 review-and-fix rounds** (3 for security-critical work), tests re-verified after each. Blocking items at the cap: stop and escalate with residual risks.
- **Panel (optional):** only when requested or on high-stakes releases. Send one brief through the harness catalog; never hardcode providers or endpoints. Merge findings, dedupe on `file:line` plus mechanism (highest severity wins), take the strictest verdict; settle disputes by reproduction, never majority, and record dissent as residual risk.
- **Read-only honesty:** read-only subagents have file-edit tools restricted, but shell access (kept for `git diff`/`git log`) is not universally sandboxed. Read-only is tool restriction plus discipline: never modify files during review.
