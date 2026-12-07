# Code Review & Ship Gate

Load this file for independent reviews, security audits, or pre-ship checks.

## 1. Review Tiers

- **Self-Review (Author):** Required on every Standard/High-Risk change. Inspect the full diff, verify edge cases, and confirm tests cover observable behavior.
- **Independent Review (Fresh Subagent):** Required for shared-branch merges, High-Risk refactors, Security STOP triggers, or explicit ship checks. Dispatch a fresh read-only `reviewer` (code/diff) or `auditor` (security/release gate) that did not write the change.

## 2. Deterministic Diff Subject

Never review an empty `HEAD..HEAD` range. Compute the review target explicitly:

```bash
DEFAULT_REF=$(git symbolic-ref --short refs/remotes/origin/HEAD 2>/dev/null || true)
BASE=$(git merge-base "${DEFAULT_REF:-origin/main}" HEAD 2>/dev/null \
  || git merge-base origin/main HEAD 2>/dev/null \
  || git merge-base main HEAD 2>/dev/null \
  || git merge-base origin/master HEAD 2>/dev/null \
  || git merge-base master HEAD 2>/dev/null \
  || echo 4b825dc642cb6eb9a060e54bf8d69288fbee4904)
```

When `git rev-parse --verify HEAD >/dev/null 2>&1` succeeds, inspect committed branch changes (`git diff "$BASE"..HEAD`); always include staged (`git diff --cached`), unstaged (`git diff`), and untracked files relevant to the task.

## 3. Reviewer Brief

Provide every independent reviewer with:
1. Task goal and constraints (including project `RULES.md` if present).
2. Exact diff range / changed files.
3. Verification commands run and their observed outputs.
4. Explicit review scope (general correctness, security boundary, or release readiness).

## 4. Evidence-Backed Findings

Do not report speculative or stylistic nits as defects. Every finding must include:
- **Severity:** `CRITICAL` | `HIGH` | `MEDIUM` | `LOW`
- **Age:** `INTRODUCED` (caused by this change) | `PRE-EXISTING` (already present before this diff)
- **Location:** Exact `file:line`
- **Failure Scenario:** Concrete mechanism or reproduction showing why it breaks
- **Fix Direction:** Minimal change that resolves the root cause

## 5. Ship Gate & Severity Policy

| Severity | Age | Gate Impact | Action |
|---|---|---|---|
| `CRITICAL` / `HIGH` | Any | **BLOCK** | Must fix and re-verify before shipping |
| `MEDIUM` | `INTRODUCED` | **BLOCK** | Fix, or obtain explicit user deferral with recorded reason |
| `MEDIUM` | `PRE-EXISTING` | **WARN** | Fix if trivial, otherwise record in PR/commit body |
| `LOW` | Any | **PASS** | Optional; fix or note without blocking |

**Verdicts:**
- `reviewer`: `APPROVE` (no blocking findings) | `WARN` (non-blocking findings noted) | `BLOCK` (blocking findings present)
- `auditor`: `GATE: GO` | `GATE: NO-GO`

## 6. Round Caps & Multi-Model Panels

- **Round cap:** Maximum **2 review-and-fix rounds** (3 max for security-critical work). Re-verify tests after every fix round. If blocking items remain at the cap, stop and escalate to the user with residual risks.
- **Multi-model panel (optional):** Use only when requested or on high-stakes releases. Dispatch the same brief to independent models from the harness catalog without hardcoding private providers or endpoints. Evaluate every finding on evidence—never dismiss a valid, reproducible defect by majority vote.
- **Read-only honesty:** Harnesses restrict file-edit tools on read-only subagents, but shell access (kept for `git diff`/`git log`) is not universally sandboxed—and on Codex, subagents inherit the parent session's live sandbox and approval controls. Treat read-only enforcement as tool restrictions plus strict reviewer discipline, and never modify files during review.
