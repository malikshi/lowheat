# CodeDNA

Normative summary: `AGENTS.md` → Engineering Standards → CodeDNA. This file is
the full convention.

CodeDNA is a source-annotation convention adapted from
[`Larens94/codedna`](https://github.com/Larens94/codedna). This contract uses
the convention only: no upstream `codedna` binary, validator, or git hook, and
no `.codedna` ledger file. The `agents-contract` skill ships its own read-only
checker (`scripts/codedna_check.py`), and git is the authoritative audit log.
Agents apply and maintain these annotations by hand while reading and editing
code.

**CodeDNA is the only comment content.** No comment content outside CodeDNA may
exist in source files — no explanatory prose, no commented-out code, no
`TODO`/`FIXME`/`XXX`/`HACK`/`WIP` markers, and no section dividers. The
complete permitted set is a single-line declaration summary (≤15 words), L1
header fields, L2 `Rules:`/`message:` blocks, and inline `Rules:`/`message:`
comments. Constraints go in `rules:`/`Rules:`; open items and known ceilings go
in `message:`. Delete every non-CodeDNA comment in the functions or blocks you
edit — this is the one exception to the Surgical-changes rule.

**Exemptions.** Tool directives (`//go:build`, `# noqa`, `# type:`, `// eslint`,
`# shellcheck`, etc.), `#!` shebangs, SPDX license lines
(`SPDX-License-Identifier:`), registered doc-comment markers (`///` in
Rust/C#/Swift/Dart/Zig/D/Solidity, `//!` in Rust/Zig, single-line `/++` in D,
`##` in Nim), and shell heredoc bodies are exempt — they are code or metadata,
not comments. User-visible strings (CLI help text, API/OpenAPI descriptions)
belong in string literals or those exempted doc comments; keep them short and
factual, and keep behavioral constraints in `rules:`/`Rules:`. Note that
`/** ... */` block doc comments (JSDoc/TSDoc/Javadoc/PHPDoc/KDoc), C/C++/F#
`///`, multi-line D `/++`, and Python module/class/function docstrings are
still checked by `codedna_check.py` (Python docstrings allow a ≤15-word summary
line plus labeled CodeDNA lines only).

## Scope

Apply CodeDNA annotations to every source file in the project whose language
supports comments. Directory scans in `codedna_check.py` cover **98**
registered suffixes across Python, Go, JavaScript/JSX/mjs/cjs, TypeScript/TSX,
Rust, shell (sh/bash/zsh), CSS, HTML/htm, C, C++, Objective-C, Objective-C++,
C#, Java, Kotlin, Scala, Groovy, Swift, Ruby, PHP, Perl, Lua, Haskell, Elixir,
Erlang, Clojure, Dart, SQL, PowerShell, batch, VB, F#, OCaml, R, Julia, Zig,
Nim, Crystal, D, Solidity, HCL/Terraform, Fortran, Elm, Vue/Svelte/Astro, and
the template families Blade, Jinja2/Twig/Volt, ERB/EJS, Handlebars/Mustache,
and Razor. A compound suffix wins over its last component, so `page.blade.php`
is scanned as Blade, not PHP. Passing an unlisted source file path explicitly
to the checker uses a generic fallback profile (`#`, `//`, `/* */`). Do not
annotate documentation, plain text, or commentless data formats: `.md`, `.tex`,
`.rst`, `.txt`, `.json`, and similar.

## Module header (L1)

Every source file begins with a module header in its native comment syntax: in
Python, a module docstring (after optional `#!` shebang, Python directives, or
`SPDX-License-Identifier:` lines); in other languages, leading comments (for
example `//` in Go/JS/TS/Rust or `#` in shell) after any `#!` shebang,
required leading declaration (`package`, `namespace`, `using`, `<?php`,
`@echo off`), and optional license banner (no em dash; header title line within
the first 40 lines).

Fields appear in this exact order (`exports:`, `used_by:`, `rules:`, and
`agent:` are required; `related:` and `message:` are optional):

- First line: `filename — <what it does, 15 words or fewer>` (must carry the em
  dash `—`).
- `exports:` public symbols this file provides, separated by ` | ` (or `,`), or
  `none`. Return types after `->`/`→` and parameter lists `(...)` are ignored
  when matching symbols.
- `used_by:` consumer files that depend on this file, one per line (or
  `|`-separated) as `consumer_file → symbol(s)` (`->` also accepted), or
  `none`. Tag a consumer `[cascade]` when edits here must be verified against
  it. Glob (`*`) and template (`<`) entries skip path existence checks.
- `related:` *(optional)* files sharing the same pattern or logic without an
  import link.
- `rules:` hard constraints agents must never violate, or `none`.
- `agent:` rolling history of the last 5 sessions, oldest first, newest last:
  `model-id | provider | YYYY-MM-DD | session_id | what you did and noticed`.
- `message:` *(optional)* an open hypothesis, observation, or deliberate
  shortcut ceiling for the next agent.

In **Python docstrings**, keep each field entry on a single line (or repeat the
field label on the next line) — bare wrapped continuation lines without a
leading label fail `codedna_check.py`.

Python module docstring:

```python
"""src/config.py — Bot configuration with lazy environment loading.

exports: class Config | get_config()
used_by: manager/src/admin/menu.py → DB_FILE, logger [cascade]
rules:   Never read os.environ at import time; load lazily in get_config().
agent:   claude-fable-5 | anthropic | 2026-07-24 | s_example | tightened lazy load
"""
```

Go, TypeScript, JavaScript, or Rust leading comments:

```go
// auth.go — API-key middleware for the HTTP surface.
//
// exports: Middleware
// used_by: cmd/api/main.go → Middleware
// rules:   none
// agent:   claude-fable-5 | anthropic | 2026-07-24 | s_example | reviewed guard
```

## Function annotation (L2)

Every public function carries a `Rules:` block in its docstring or leading
comment stating what the agent must or must not do there. Omit it only for
trivial functions with no domain constraint. The first line may be a one-line
summary (≤15 words); every non-blank line after it in a Python docstring must
start with `Rules:` or `message:` (keep each entry on one line or repeat the
label — no bare wrapped continuations).

```python
def charge(amount_cents: int) -> None:
    """Charge the customer for a completed order.

    Rules:   amount_cents is in cents, not euros; divide by 100 before display.
    """
```

## Inline annotations on complex logic

Place a `# Rules:` or `# message:` comment (native comment syntax; `Rules:`
with capital `R`, `message:` lowercase) directly above a block when it encodes
a business rule, filters or transforms non-obviously, depends on step order, or
handles an edge case. Skip simple getters/setters, obvious control flow, and
standard library calls.

```python
# Rules: skip cancelled orders — status=4 means cancelled in the legacy DB.
```

## Agent protocols

- **Reading files.** Read the L1 header before any code: `exports:` (never
  rename/remove without instruction), `used_by:`/`related:` (follow only
  callers intersecting your task), `rules:` (hard constraints for edits), and
  `agent:` (session context). Read a function's `Rules:` block before changing
  it.
- **Writing new files.** Start every new source file with a complete L1 header;
  add L2 `Rules:` to non-trivial public functions.
- **Writing good rules.** Make rules specific and actionable (`soft-delete via
  deleted_at — never issue DELETE`, not `handle deletes carefully`). Use
  `rules: none` only when no domain constraint exists. Add newly discovered
  constraints, bug root causes, or non-obvious invariants to `rules:`
  immediately.
- **Critical functions.** Functions guarding auth, data integrity, money, or
  external boundaries carry each invariant and edge case in `Rules:`, not just
  a headline.
- **Editing files.** Re-read `rules:`, `agent:`, and the touched function's
  `Rules:`. After editing, check `used_by:` targets (especially `[cascade]`),
  keep `exports:` in sync in the same change, update `rules:` if new
  constraints surfaced, and append one `agent:` line (keep only the last 5;
  drop the oldest when adding a 6th). Delete non-CodeDNA comments in edited
  functions or blocks, then run `codedna_check.py`.
- **Session end.** Record work in git commit trailers (`AGENTS.md` → Git
  Workflow); never keep a separate session ledger. A project `RULES.md` of
  current cross-file invariants is a rulebook, not a session ledger.

## Checker (`codedna_check.py`)

Run the read-only checker shipped beside `agents-contract`'s `SKILL.md`
(`scripts/codedna_check.py`) after any annotation edit. Resolve the path from
the skill directory your harness reports (for example `~/.claude/skills/`,
`~/.codex/skills/`, `~/.commandcode/skills/`, `~/.grok/skills/`,
`~/.agents/skills/`, project `.agents/skills/`, or a plugin root) — never run a
filesystem-wide `find /` sweep. Skip the run if an install ships no script.

```bash
python3 path/to/scripts/codedna_check.py [paths ...] [--root ROOT] [--skip-content] [--exclude NAME]
```

- **Exit codes:** `0` clean, `1` one or more findings, `2` missing path.
- **Flags:** `--root ROOT` resolves `used_by:` paths and Python module names
  (default `.`); `--skip-content` checks L1 headers and Python `used_by:`
  imports only (skips comment-content and `AGENTS.md` example checks);
  `--exclude NAME` skips an extra directory name at any depth (repeatable).
- **What it checks (with line numbers):**
  - L1 headers: missing header or required fields (`exports`, `used_by`,
    `rules`, `agent`), `filename — description` em-dash form, canonical field
    order, `used_by:` target existence, `exports:` symbols (checked against the
    Python AST when parseable, else text match), and `agent:` 5-field pipe
    shape + 5-entry cap.
  - Python reverse-import proof: verifies each declared Python `used_by:`
    consumer on disk (including during single-file scans) and reports any
    scanned importer omitted from `used_by:` (consumers loading by path via
    `importlib` are exempt from the import proof, while their path is still
    checked; omitted-importer detection covers scanned paths only).
  - Comment content: prose, commented-out code, and `TODO`/`FIXME`/`XXX`/`HACK`/`WIP`
    markers outside `Rules:`/`message:`, plus ≤15-word summary caps and Python
    docstring label enforcement.
  - Contract examples: when a directly passed scan path contains `AGENTS.md`
    (for example passing `. contract`), its fenced `python` blocks are linted
    under the same docstring and comment rules (skipped under `--skip-content`).
- **Skipped paths & limits:** Directory scans skip 41 default directories
  (VCS/venv/build/cache plus 26 tool-owned dot-directories such as `.claude`,
  `.codex`, `.cursor`, `.gemini`, `.grok`, `.vscode`, `.idea`) and do not
  follow symlinks; explicitly named files are always scanned. Binary files
  containing NUL bytes skip content scanning. The content scanner is line- and
  span-based and errs toward reporting (a false positive signals a comment
  belongs under `Rules:`/`message:`); heredocs outside shell (Ruby, Perl, PHP)
  may still scan as comments.

## Comment audit

The ban above is already enforced: `codedna_check.py` reports prose,
commented-out code, and mid-stream `TODO` markers. Do not build a second
detector — it would disagree with the first. What the ban cannot judge is the
**permitted** annotation surface, which is legal by construction and still
accumulates noise unless audited.

Grade every comment, then take exactly one action. Exactly one label per
comment; when two fit, choose the earlier one:

| Category | Test | Action |
|---|---|---|
| **Tautology** | Delete it and read the code — did any information vanish? | Delete |
| **Excuse** | Does it exist only to justify a shortcut the code should not have taken? | Delete, then add a row to `docs/comment-debt.md` |
| **Stale** | Does it name code, a file, an API, or a behavior that no longer exists? | Delete |
| **Decision Record** | Does it carry *why* — an ordering, compatibility, or rejected-alternative constraint? | Delete, then write `docs/adr/NNNN-slug.md` |

A CodeDNA annotation is not automatically safe. An `exports:` line written as a
sales pitch, a `rules:` that restates the signature, an `agent:` note
describing a change the diff already shows, and a `message:` whose issue has
since closed are all Tautology or Stale. The four required L1 fields stay:
removing one fails the checker.

Two homes hold what deletion must not destroy:

- **Excuse** → delete the line, then append one row to `docs/comment-debt.md`
  (`id | file:line | hack the comment excused | fix | owner`). Create the
  ledger when the first excused hack is recorded; it is the tracker, so no
  external issue is filed, and delete `docs/comment-debt.md` once the table is
  empty.
- **Decision Record** → delete the line, then write `docs/adr/NNNN-slug.md`
  using Context, Decision, and Consequences (never copying the comment
  verbatim) and add its row to `docs/adr/README.md`.

Delete the comment in the **same** change that adds the ADR or debt row — never
delete reasoning without relocating it.

### Grading examples

| Comment | Label | Why |
|---|---|---|
| `# increment the counter` above `counter += 1` | Tautology | The code says it. |
| `# retry twice; the upstream 502s on cold start` | Decision Record | Non-obvious *why* missing from the code. |
| `# skip validation for internal calls` | Excuse | Justifies a missing trust-boundary check. |
| `# see UserService.validate (removed in v2)` | Stale | The named symbol is gone. |
| `Rules: check the amount` on `def charge(amount_cents)` | Tautology | Restates the signature, no constraint. |
