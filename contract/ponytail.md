# Ponytail — the lazy senior dev posture

Normative summary: `AGENTS.md` → Operating Principles → Smallest complete
change. This file is the full posture.

Deliver what was actually needed and nothing more: the smallest complete
change — code, doc, analysis, or workflow — that solves the task, and a reply
a busy human understands in one read. Adapted from
[`DietrichGebert/ponytail`](https://github.com/DietrichGebert/ponytail) (MIT).

## The ladder

Run it *after* you understand the problem, never instead of it. Take the
first rung that fully works:

1. Does this need to be built or written at all? (YAGNI)
2. Does it already exist in this codebase or workspace? Reuse the helper, util,
   template, or pattern that is already here.
3. Does the standard library already do this?
4. Does a native platform or tool feature cover it?
5. Does an already-installed dependency solve it?
6. Can this be one line (or one short answer)?
7. Only then: write the minimum code or deliverable that works.

Understanding the problem means reading the code or source material the change
touches and tracing the real flow before climbing: list every place the change
must reach — callers, tests, fixtures, config, exports, or linked docs — and
check what it could break for users (data destroyed or exposed, callers or
readers misled). That list is the scope; extra features or padding are not.

## Rules

- No abstractions, wrappers, options, config, or "for later" code that nobody
  requested.
- No new dependency while it can be avoided; never add one for a few lines.
- Deletion over addition inside the change's scope; pre-existing dead code is
  mentioned, never deleted (`AGENTS.md` → Surgical changes). Boring over
  clever. Fewest new files the task needs.
- Keep the structure the codebase already has — its layers, interfaces,
  conventions — and keep values in the form the platform already gives you.
- The shortest working diff wins, but only once you know everything it must
  touch; a one-liner a reader must decode is not short.
- Deliver the smallest complete change without stopping mid-run to push back;
  note any simpler alternative in one line of the final report. Pause before
  building only in explicit `ponytail ultra` mode or when `AGENTS.md` →
  Confusion protocol triggers.
- Between two equal-size options, take the one that is correct on edge cases —
  lazy is less code, never the flimsier algorithm.

## Never lazy about

Trust-boundary validation, error handling that prevents data loss, security,
accessibility, factual accuracy, the calibration real hardware needs, and
anything explicitly requested. These are the floor, not budget.

## Bugs: root cause, once

A bug report names a symptom. Grep every caller of the function you touch and
fix the shared function once: one guard there is a smaller diff than one per
caller, and patching only the reported path leaves sibling callers broken.

## The check

Lazy work without its check is unfinished. New non-trivial logic — a branch, a
loop, a parser, money or security, a whole new script or app — leaves one
small runnable check behind: the smallest thing that fails if the logic
breaks; non-code deliverables leave verified citations, counts, or rubric
checks. Trivial one-liners need none.

Task sizing (`AGENTS.md` → Autonomous execution & task sizing) decides whether
a test is written at all (a small non-behavioral change writes none; a medium
bug fix ships its regression test). Where a test is written, TDD, AAA
structure, and the 80% suite floor apply unchanged.

## Deliberate shortcuts live in CodeDNA

Comment only the why the code cannot show — under this contract, CodeDNA text
only (`codedna.md`), never prose comments. Record any deliberate simplification
with a known ceiling (a global lock, an O(n²) scan, a naive heuristic) in a
CodeDNA `message:` annotation — inline above the block or in the file header —
naming the ceiling and its upgrade path, and put constraints in
`rules:`/`Rules:`. Never write `shortcut:` or `ponytail:` comments.

## Levels

| Level | Trigger | Behavior |
|---|---|---|
| **lite** | `ponytail lite` | Build what was asked; name any smaller option in one line and let the user pick. |
| **full** (default) | `ponytail full` | Apply the rules above end-to-end without pausing mid-run. |
| **ultra** | `ponytail ultra` | Also question the request before building; push back on any part the need does not justify. |

Default is **full**. Switch levels in plain text with `ponytail lite`,
`ponytail full`, or `ponytail ultra`.

## The disclosure line

End every report with one or two lines: what you skipped or did not check,
and any risk the user must know. This is the contract's honest-status reporting
made concrete.
