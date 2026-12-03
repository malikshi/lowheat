# RTK — Rust Token Killer

Normative summary: `AGENTS.md` → Execution & Delivery → Command Style. This
file is the full reference.

Token-optimized CLI proxy ([`rtk-ai/rtk`](https://github.com/rtk-ai/rtk)).
Prefix shell commands with `rtk` to cut noisy bash output before it reaches
context. Full reference: `rtk --help`. Verified against **rtk 1.3.0** — run
`rtk --version` for your build, and check subcommand coverage with `rtk --help`
or `rtk rewrite -- "<cmd>"` (exit `0`/`3` = filtered, `1` = no filter). For
proxied tools, subcommand help is the wrapped tool's help (`rtk ls --help`
prints `ls` help); RTK's own commands keep theirs. Instruction-only: this
contract installs no RTK hook.

## The one rule: decide by intent, never by size

RTK compresses **shell command output** before it enters context. Wrap what you
only *read*; keep raw what you will *use* — apply, parse, redirect, or edit
from. You cannot know output size before running, so **size is never a decision
input**. Pick the mode once, *before* running, from intent:

| You will… | Mode | Why |
|---|---|---|
| Skim for signal — status, listings, logs, test/build runs | `rtk <cmd>` | noise compressed; errors, diffs, and exit codes kept |
| Judge pass/fail | `rtk <cmd>` | exit codes pass through; on failure the recall store (`sqlite` by default, or `tee`) keeps full output |
| Explore structure rather than values — trees, deps, `rtk json --keys-only` | `rtk <cmd>` | structure is the signal; bodies are noise |
| Apply or parse exact output — diff/patch, JSON, CSV, `--format`, redirect | **raw** | compression corrupts bytes and structure |
| Handle secrets, credentials, or exact config | **raw** | RTK does not mask and records commands/elisions under `~/.local/share/rtk/` |
| Follow output that grows — `tail -f`, watch, live logs | **raw** | RTK buffers, so it can hang |
| Read a file with line numbers, any size | `rtk read <file> -n` | verbatim at default level; `-n` numbers lines, normalizes CRLF→LF, exits 1 on non-UTF-8 |
| Read a file with exact bytes/line endings | **native Read/Grep** | lossless; Read caps lines/call, native Grep truncates very long lines |

**Wrap what you skim, keep exact what you need exact.** One command, one mode,
chosen up front — no measuring, no double run. Commands outside this catalogue
may still match built-in or project-local TOML filters (check via
`rtk rewrite -- "<cmd>"`) and otherwise fall back to raw passthrough; when
unfiltered output is required, run raw or `rtk bypass <cmd>` (raw + tracked).

### Lossy modes are opt-in

Plain `rtk <cmd>` keeps errors, diffs, stack traces, and exit codes. Lossy
switches are **opt-in**: `rtk read -l minimal`, `rtk read -l aggressive`,
`rtk read -m <N>` (structural preview capped at N lines — signatures and
imports, not first N lines; use `--head-lines N` for that), and `rtk smart`
(2-line summary). Use them only to skim something huge and unimportant, never
as default. `rtk read` without `-l` copies the file verbatim.

> **`--ultra-compact` / `-u` are removed** (1.0.0 breaking change): before a
> subcommand they fail (`rtk -u ls`); after a subcommand `-u` belongs to the
> wrapped tool (`rtk ls -u`).

### The fallback is one-way

If a wrapped view hid needed detail, recover a slice or match with
`rtk recall <hash> [--from N | --lines N | --grep <re> | --full]` or re-run
**raw once** and stop wrapping that command type (`rtk discover` flags these).
Raw-first then wrap is never worth it. RTK also auto-falls back to raw on an
unrecognized flag (e.g. `rtk wget -q …`); check `rtk gain --failures` before
trusting an unfiltered result.

## Fidelity zones (mnemonic)

- 🟢 **Wrap freely** — noisy output you skim: `rtk ls`, `rtk tree`,
  `rtk git status`, `rtk git log`, `rtk docker ps`, `rtk pip list`, `rtk deps`,
  and test/build runs (`rtk cargo test`, `rtk pytest`, `rtk err <cmd>`). Expect
  inline recovery hints (`[+3431 hidden: rtk recall 0eabbc130600]`).
- 🔴 **Run raw** — exact bytes matter: diffs/patches to apply (`git diff`,
  `git show`), parsed/redirected output (JSON, `--format`, `> file`), secrets/
  credentials/exact config, streaming (`tail -f`, `-f`), or piped input to
  another command.
- 🟡 **Not sure? Wrap once.** Fallback is one-way, and `rtk discover` identifies
  poor fits.

### When compression is unsafe

Piped output is unsafe to compress: on non-TTY pipes RTK can emit a compressed
summary instead of matches (RTK [#1282](https://github.com/rtk-ai/rtk/issues/1282))
and has emitted ANSI codes (RTK [#1409](https://github.com/rtk-ai/rtk/issues/1409),
fixed). Run anything parsed or redirected raw, and set `NO_COLOR=1` if escape
codes leak. Failures are never lost: on non-zero exit RTK keeps full output in
its configured recall store (`sqlite` `recall.db` by default, or `tee` logs).

## Grep is lossy by design

`rtk grep` and `rtk rg` group matches by file, strip whitespace, and truncate
lines — good for surveys ("which files mention X"), not exact `line:content`.
Use native Grep for precise lines or edit input. On elision RTK prints
`[+N hidden: rtk recall <hash>]`; `rtk recall <hash>` retrieves the gzipped
elision from `~/.local/share/rtk/recall.db` without re-running (use
`--from`/`--lines`/`--grep` to slice recalled output, or `--full` for all of
it). `rtk config recall` selects `sqlite` (exact), `tee` (full log), or
`disabled`; `rtk gain --recalls` measures per-invocation recall efficiency.

Three `rtk grep` / `rtk find` behaviors (verified on 1.3.0):

- **`--max` and `--max-len` must precede the pattern.** After the pattern they
  leak to GNU grep (`--max-len` errors as unrecognized; `--max` falls through as
  per-file `--max-count` instead of RTK's global cap).
- **Default caps at 200 results (25/file) and truncates lines at 80 chars.**
  Match *count* is accurate, but file labels collapse and elide, so it cannot
  enumerate files. Single-file search may skip the line cap (`--max-len` does
  not narrow it there).
- **`rtk find` filters dot-directories and caches** (`.agents`, `.commandcode`,
  `__pycache__`, `.pytest_cache`, …) behind `[+N hidden]`; use native `find`/
  Glob to enumerate every match.

## Quick rules

Before running: (1) using output (patch/parse/redirect/edit) → **raw**; skimming
→ wrap. (2) Secret, exact config, or live stream → **raw**. (3) Otherwise
`rtk <cmd>`. Use `rtk bypass <cmd>` to run raw while tracking usage,
`rtk run <cmd>` for raw with no tracking, and `rtk rewrite -- "<cmd>"` to check
whether RTK filters a command (exit `0`/`3` = filtered, `1` = no filter).

## Commands

### Core Navigation

```bash
rtk ls                         # List directory contents (compact)
rtk tree                       # Directory tree (compact)
rtk read <file>                # Read file (verbatim at default --level none)
rtk read -l aggressive <file>  # Read with lossy aggressive filtering (opt-in)
rtk read -m 40 <file>          # Structural preview capped at 40 lines (signatures/imports)
rtk read --head-lines 40 <file> # First N lines, byte-exact at default level
rtk read --tail-lines 40 <file> # Last N lines
rtk smart <file>               # Generate a 2-line technical summary (lossy)
rtk find "*.go" .              # Find files (also: rtk find . -name "*.go")
rtk grep -rn "pattern" dir     # Compact grep; flags pass through, -r walks dirs
rtk grep --context-only "pat" dir # Match context only (omit full lines)
rtk grep "pattern" file        # Single file: no -r needed
rtk rg "pattern" dir --type go # ripgrep flags (--type, -g) need rtk rg
rtk ast-grep run -p '<pat>' .  # ast-grep via RTK (--json passes through)
rtk wc <file>                  # Compact line/word/byte counts
rtk diff <file1> <file2>       # Condensed diff; exit 0 same, 1 diff, 2 error
```

### Git Operations

```bash
rtk git status                 # Compact git status
rtk git log --oneline -10      # Compact log (default: last 10)
rtk git diff                   # Skim a review diff (raw for applying/parsing)
rtk git show <commit>          # Compact commit view (bare blob/peel syntax stays byte-exact)
rtk git ls-tree --name-only HEAD # Group consecutive paths by directory (--name-only / --name-status)
rtk git blame <file>           # Blame (passes through to git)
rtk git add / commit / push / pull  # One-line confirmations ("ok <hash>", "ok <branch>")
rtk git branch                 # Compact local branches (-r for remote; raw git branch -a for both)
rtk git fetch / stash / worktree    # Compact forms of each
rtk git -C <path> <cmd>        # Run against another checkout (like git -C)
rtk gt stack                   # Graphite stacked PR commands (when gt installed)
```

### Go Development

```bash
rtk go build ./...             # Go build with compact output
rtk go test ./...              # Go test with compact output
rtk go vet ./...               # Go vet with compact output
rtk go mod tidy                # Go mod tidy with compact output
rtk golangci-lint run          # Go linting with compact output
```

### JavaScript And Frontend Development

```bash
rtk npm test                   # npm run with filtered output
rtk npx tsc --noEmit           # npx routes known tools to compact filters
rtk pnpm test                  # pnpm with compact output
rtk pnpm list                  # Dependency tree (ultra-dense)
rtk pnpm outdated              # Outdated packages: "pkg: old → new"
rtk pnpm typecheck             # Typecheck via the tsc filter
rtk bun test                   # Bun runtime with compact output
rtk bun install / build / run  # Package, build, and script output, filtered
rtk bunx                       # bunx passthrough + auto-filter
rtk jest                       # Jest with compact output
rtk vitest                     # Vitest with compact output
rtk tsc --noEmit               # TypeScript compiler with grouped errors
rtk next build                 # Next.js build with compact output
rtk ng build                   # Angular build (compact tables; other ng pass through)
rtk lint .                     # ESLint with grouped rule violations
rtk prettier --check .         # Prettier format checker
rtk format --check .           # Universal format check (prettier, black, ruff; omit --check only to write — ruff rewrites in-place without it)
rtk playwright test            # Playwright E2E with compact output
rtk prisma generate            # Prisma with compact output
rtk ctest                      # CTest with compact output
```

### Python Development

```bash
rtk pytest -q                  # Pytest with compact output
rtk ruff check .               # Ruff linting with compact output
rtk ruff format --check .      # Ruff format check with compact output
rtk mypy .                     # Type checking with grouped errors
rtk pip list                   # Pip list with compact output (auto-detects uv)
rtk pip outdated               # Outdated packages
rtk sqlfluff lint models/      # SQLFluff SQL linting with compact output
rtk uv run <cmd>               # uv run with compact output (preserves uv env)
rtk deno test                  # Deno runtime with compact output
rtk deno lint / check          # Deno lint and type-check, download noise stripped
```

### Rust, Ruby, .NET, Build, And Android

```bash
rtk cargo test                 # Cargo with compact output
rtk cargo build / clippy / check / nextest  # Per cargo subcommand
rtk make                       # Build output with errors/warnings kept, noise stripped
rtk rake test                  # Rake/Rails test with compact output
rtk rubocop                    # RuboCop linter with compact output
rtk rspec                      # RSpec test runner with compact output
rtk dotnet test                # .NET commands with compact output
rtk gradlew test               # Android Gradle wrapper with compact output
rtk sbt test                   # SBT (Scala Build Tool) with compact output
rtk mvn test                   # Maven with compact output (test, package, deploy…)
rtk mvnd test                  # Maven Daemon (mvnd) — same filters as rtk mvn
```

### PHP Development

```bash
rtk php artisan list           # PHP runner with compact artisan/syntax output
rtk phpunit                    # PHPUnit test runner with compact output
rtk phpstan analyze            # PHPStan analyzer with compact output
rtk phpt                       # PHP run-tests.php (.phpt) with compact output
rtk pest                       # Pest test runner with compact output
rtk paratest                   # ParaTest parallel test runner with compact output
rtk ecs                        # EasyCodingStandard style fixer with compact output
rtk pint                       # Laravel Pint (PHP-CS-Fixer) with compact output
```

### GitHub & GitLab CLI

```bash
rtk gh pr list                 # PR list with compact output
rtk gh pr view <number>        # PR view with compact output
rtk gh issue list              # Issue list with compact output
rtk gh run list                # Workflow runs with compact output
rtk glab mr list               # GitLab CLI with compact output
```

### Cloud, Containers, Infrastructure, And Databases

```bash
rtk aws sts get-caller-identity # AWS CLI with compact JSON output
rtk docker ps                  # Docker with compact output
rtk docker images / logs <c>   # Image list; deduplicated container logs
rtk docker compose ps          # Compose services
rtk kubectl pods / services / logs <pod> # Pod/service list and deduplicated logs
rtk oc pods / services / logs <pod>      # Same shapes for OpenShift (oc)
rtk helm list                  # Compact Helm release table
rtk terraform plan             # Planned changes summary, condensed resource diffs
rtk tofu plan                  # OpenTofu plan (same condensed filter as terraform plan)
rtk ansible-playbook site.yml  # Compact Ansible playbook run summary
rtk nix search nixpkgs <query> # One line per package (first 20 + recall hint; --json/-v/--debug and other nix pass through)
rtk psql -c "select 1"         # PostgreSQL output with compact tables
rtk curl https://example.com   # Curl with auto-JSON detection
rtk wget <url>                 # Download with compact progress output
```

### Testing & Linting

```bash
rtk test <cmd>                 # Run tests, show only failures
rtk err <cmd>                  # Run command, show only errors/warnings
rtk err --shell <sh> '<script>' # One quoted command string through that shell
rtk run -c '<script>'          # Shell string through sh (cmd on Windows)
rtk run --shell fish -c '<script>'  # Explicit shell for shell-specific syntax
rtk lint <cmd>                 # ESLint with grouped rule violations
rtk lint biome                 # Other linters supported (biome, …)
rtk log <file>                 # Filter/deduplicate a log file (stdin if omitted)
rtk summary <cmd>              # Run command and show heuristic summary
```

`rtk run`, `rtk err`, `rtk test`, and `rtk summary` exec argv directly (no
globs, vars, or shell operators; exit `127` missing, `126` not executable). Use
`-c` / `--shell` only when shell syntax is needed.

### Data & Config

```bash
rtk json <file>                # Show JSON (compact values)
rtk json --keys-only <file>    # Keys and types for large/nested JSON
rtk deps                       # Summarize project dependencies
rtk env -f <FILTER>            # Env vars by name (-f PATH, -f AWS); full values
rtk pipe [-f <FILTER>]         # Read stdin, apply named filter (or --passthrough), print filtered output
```

## Meta Commands

```bash
rtk gain --text                # Static token summary (use --text in autonomous runs; bare rtk gain launches --watch TUI if llm-proxy runs)
rtk gain --graph               # ASCII graph of 30-day daily savings
rtk gain --history             # Command-level savings history
rtk gain --daily / --weekly / --monthly # Period breakdowns
rtk gain --quota [--tier pro|5x|20x]    # Monthly quota savings estimate (default: 20x)
rtk gain --failures            # Commands that fell back to raw execution
rtk gain --recalls             # Per-filter recall efficiency (elisions vs per-invocation recalls)
rtk gain --project             # Restrict to current project
rtk gain --watch               # Live interactive dashboard (hangs unattended runs)
rtk gain --by-method           # Attribution (--by-rule / --by-layer / --by-pipeline / --pipeline <NAME> / --shadow)
rtk gain --all --format json   # All-time breakdowns in json or csv (machine-readable; parse directly)
rtk gain --reset [--yes]       # Reset token savings and recall stats to zero
rtk cc-economics               # Claude Code spending vs RTK savings analysis
rtk config [--create]          # Show or create RTK configuration
rtk config recall [mode]       # Recovery mode: sqlite (exact) | tee | disabled
rtk telemetry <status|enable|disable|forget> # Manage telemetry consent and data
rtk learn                      # Learn CLI corrections from Claude Code error history
rtk bypass <cmd>               # Run raw, track usage (former deprecated alias: rtk proxy)
rtk run <cmd>                  # Run raw, no filtering or tracking
rtk recall <hash> [--full|--from N|--lines N|--grep <re>] # Recall elided output by hash prefix (--list lists entries; --from and --lines are mutually exclusive)
rtk discover                   # Missed-savings scan (current project)
rtk discover --all --since 7   # All projects, last 7 days (--limit, --format json)
rtk session                    # Show RTK adoption across Claude Code sessions
```

## Hooks & Filters

Optional project-local filter/hook surface (not needed for wrap/raw decisions;
this contract stays instruction-only):

```bash
rtk init [-g] [--agent <agent>] # Install RTK instructions/hooks locally or globally (--show inspects config)
rtk rewrite -- "<cmd>"         # Rewrite raw command to RTK equivalent
rtk hook <tool|check>          # Hook processor (claude, codex, cursor, gemini, copilot, droid, antigravity, opencode, trae, vibe; check = dry-run)
rtk hook-audit                 # Hook rewrite audit metrics (needs RTK_HOOK_AUDIT=1)
rtk trust / rtk untrust        # Trust or revoke project-local TOML filters
rtk verify [--require-all]     # Verify hooks & TOML filter inline tests (--filter <name>, --require-all for CI)
rtk pipeline <show|validate|explain|test|bench|eval|...> # Inspect, validate, benchmark, or shadow-evaluate pipelines
rtk methods list               # List registered compression methods and contracts
rtk plugins new|list|build     # Author and link custom Rust pipeline methods
rtk tasks list                 # List configured delegation tasks and bindings
rtk llm-proxy <setup|start|stop|status|stats|config|service> # Transparent LLM proxy daemon
```

`rtk rewrite` hook contract: exit `0` = rewrite printed and allow-covered;
`1` = nothing printed, run unchanged; `2` = deny matched (empty stdout defers
to host deny; printed message = pipeline rule, block with it); `3` = rewrite
printed, approval deferred to host (still a rewrite — `REWRITTEN=$(rtk rewrite
-- "$CMD") || exit 0` drops it). Hooks must handle all four.

## Analytics — measure *net* savings

`rtk gain --text` reports **gross** tokens saved; optimize for **net** savings
(gross minus raw re-runs when compression hid detail and instruction overhead).
Use the `Meta Commands` above to tune wrapping:

- **High `--history` savings on noisy commands** → keep wrapping; **low/zero**
  → run raw and stop wrapping.
- **Immediate raw re-run after `rtk`** → net loss; stop wrapping that command.
- **`rtk discover`** surfaces high-volume noisy wins — better than blanket
  wrapping.
- **Estimates only:** RTK estimates tokens as `bytes / 4` (reliable ratios,
  approximate counts) on **bash output only** — never 90% off the total bill.
  Balance `rtk gain --history` against `rtk gain --recalls`.

## Common Workflows

```bash
rtk go test ./... -run TestName -v     # Inspect failing tests
rtk pytest -q -k test_name
rtk git diff && rtk git diff --cached  # Skim changes before commit
git diff > change.patch && git apply change.patch # Export/apply patch (raw)
rtk grep -rn "TODO|FIXME" .            # Survey matches (native Grep for exact edit lines)
rtk rg "func HandleRequest" --type go  # ripgrep flags need rtk rg
rtk go vet ./... && rtk golangci-lint run && rtk ruff check . # Project health
```

## Options

```bash
-v, --verbose        # Verbosity (-v, -vv, -vvv) — before the subcommand only
--skip-env           # Set SKIP_ENV_VALIDATION=1 for child processes
-h, --help           # RTK help; proxied subcommands pass -h to the wrapped tool
-V, --version        # Print version
```
