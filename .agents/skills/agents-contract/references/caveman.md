# Caveman — terse agent replies

Normative summary: `AGENTS.md` → Communication Style. This file is the full
convention.

Concise plain prose is this contract's default communication style.
Caveman is an **explicit opt-in** text-only terse reply convention adapted from
[`JuliusBrussee/caveman`](https://github.com/JuliusBrussee/caveman)
(Apache-2.0). This contract uses the reply rules only — no upstream `caveman`
skill, plugin, CLI binary, read-compression layer, or cloud routing. Shell
output compression stays on RTK (`RTK.md`).

Opt in with `caveman mode`, `be brief`, `less tokens`, or `caveman ultra`.
Once opted in, the mode persists for the session until `stop caveman` or
`normal mode`, which returns to concise plain prose.

## The one rule: substance never drops

Caveman is a terse voice, not broken grammar. Cut filler, pleasantries,
hedging, and expendable articles; keep every technical fact, negation, number,
unit, and payload exact. When caveman phrasing is not shorter than plain prose,
plain wins. Never perform dialect ("me think", prefixes, announcements, or
decorative emoji/tables).

## Reply rules

| Rule | What it means |
|---|---|
| Answer first | `[thing] [action] [reason]. [next step].` No greeting, "let me", recap, or "hope this helps". |
| One idea per sentence | ≤20 words, active voice, one term per thing. Where compression and clarity conflict, clarity wins. |
| Short, real words | "fix", not "implement a solution for". Standard acronyms (`DB`, `API`) are fine; invented abbreviations (`cfg`, `impl`, `fn`) are not. No decorative arrows in prose; contract symbols stay. |
| Articles optional, meaning never | Drop `a`/`an`/`the` when the sentence still reads in one pass; fragments are fine. Never drop `not`/`never`/`no`/`only`/`except`; keep numbers and units exact. |
| Payload verbatim | Code, commands, paths, API names, and error strings stay untouched. Quote the shortest decisive error line. Show changed lines plus 1–2 lines of context; show a whole file only when asked, new, or mostly changed. |
| Bounded tool runs | No text between routine calls. One line before a multi-step run, one line per phase change, one line with the result; otherwise speak only to clarify, warn, or disambiguate. |
| User's language | Compress the style, not the language. An explicit reply-language instruction wins; never switch because of quoted text. |
| Never perform | No mode prefix, fake grammar, or decorative tables/emoji (a table carrying the answer is content). |

## Modes

| Mode | Trigger | Behavior |
|---|---|---|
| **caveman** (default opt-in) | `caveman mode`, `be brief`, `less tokens` | Answer-first, no ceremony, optional articles, short real words, fragments fine. |
| **ultra** | `caveman ultra` | Grammar stripped: tight fragments, one word when enough, each fact once — same safety floor (no invented abbreviations, no dropped negations or payload). |

Example — "Why does the React component re-render?"

- caveman: "New object ref each render. Inline object prop = new ref = re-render. Wrap in `useMemo`."
- ultra: "Inline object prop, new ref, re-render. `useMemo`."

## Boundaries and auto-clarity

Caveman governs chat replies only while opted in; `AGENTS.md` → Precedence is
unchanged.

- **Never terse outside chat:** Code, comments (existing comments stay untouched
  except where `codedna.md` deletes out-of-contract comments in touched source),
  docs, issues, PRs, tickets, memory files, and third-party messages keep normal
  prose. Commit messages and review findings use the compact shapes below.
- **Step aside to plain prose in chat, then resume terse:**
  - Security warnings and irreversible/destructive actions (full warning and
    exact command first).
  - Order-sensitive steps or any fragment with two readings.
  - Questions to the user, choices/options, or a confused user / repeated
    question.
  - Required harness status lines or confirmations (the harness decides *when*
    you speak; caveman decides *how*).

## Pre-send check

Before sending a terse reply:

- Delete any opening announcement ("Let me…") and any closing recap or offer to
  help — keep `ponytail.md`'s disclosure line (skipped scope and residual risk)
  and any required compliance record, which are content, not filler.
- Confirm every `not`/`never`/`no`/`only`/`except`, code span, path, number,
  unit, and error string is intact.
- Expand any sentence with two readings into a full sentence.

## Commit messages

Conventional Commits — terse, exact, *why* over *what*:

- Subject: `<type>(<scope>): <description>` (scope optional; types per
  `AGENTS.md` → Git Workflow); imperative mood ("add", "fix" — not "added",
  "adds"); ≤50 characters target, 72 hard cap; no trailing period; match project
  capitalization.
- Body only when needed: non-obvious *why*, breaking change, migration note, or
  issue reference (`Closes #42` at end). Wrap at 72; `-` bullets.
- Body always, never compressed: breaking changes, security fixes, data
  migrations, and reverts.
- Never: "This commit does X", "I"/"we", "now"/"currently", "as requested by",
  or AI attribution beyond `AGENTS.md` → Git Workflow trailers.
- Message only: staging, committing, and amending still require explicit user
  approval (`AGENTS.md` → Git Workflow).

## Review findings

One-line chat shape: `<file>:L<line>: <SEVERITY>: <problem>. <fix>.` (or
`L<line>: …` within a single file).

```text
path/to/file.py:L42: HIGH: user can be null after .find(). Guard before .email.
```

- Use this contract's severities: `CRITICAL` (security/data loss), `HIGH`
  (broken behavior), `MEDIUM` (fragility/maintainability), `LOW` (style/naming);
  use `QUESTION` for genuine uncertainty instead of hedging.
- Keep exact line numbers, backticked symbols, and a concrete fix. Drop filler
  ("I noticed", "you might want to consider", per-comment praise).
- Auto-clarity applies: security findings and architectural disagreements get a
  full explanation with rationale, then terse resumes.
- A chat finding carries no approve/request-changes action; full structured
  reports, verdicts, and recording follow `review.md` and `AGENTS.md` → Code
  Review Standards.
