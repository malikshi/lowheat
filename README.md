# lowheat

Cross-agent operating contract, workflow skills, and verification subagents for
**both software engineering and general work** (research, writing, analysis,
planning, operations). A thin core in `contract/AGENTS.md` loads detailed
companions on demand, defaults to **concise plain prose** with an optional
`caveman` terse reply mode, and runs instruction-only with zero shell hooks.

## Installation

Install through any of the four production channels — all four draw from the
same canonical `contract/` sources and `.agents/skills/` tree:

### 1. Skills CLI (`skills.sh` / Agent Skills — any compatible agent)

```bash
npx skills add malikshi/lowheat                           # all 4 self-contained skills
npx skills add malikshi/lowheat --skill agents-contract   # or pick individual skills
```

Every skill under `.agents/skills/` (`agents-contract`, `agent-teams-contract`,
`ship-check-contract`, `session-continuity-contract`) bundles the exact
companion and subagent role references it routes to under `references/`, so
full or single-skill installs work standalone with zero dead links.

### 2. Claude Code Plugin (skills + 4 rendered subagents, zero hooks)

One-step install inside Claude Code:

```text
/plugin install lowheat --marketplace malikshi/lowheat
```

Or add the marketplace first and install by name:

```text
/plugin marketplace add malikshi/lowheat
/plugin install lowheat@lowheat
```

Local testing and validation from a checkout:

```bash
claude --plugin-dir .
claude plugin validate --strict .
```

The Claude Code plugin loads all 4 skills from `.agents/skills` and the 4
Claude-rendered subagents (`agents/{reviewer,review-finder,auditor,builder}.md`)
with zero hooks.

### 3. Codex Plugin (skills + runtime role references, zero hooks)

```bash
codex plugin marketplace add https://github.com/malikshi/lowheat
codex plugin add lowheat@lowheat
```

The Codex plugin loads all 4 skills from `.agents/skills/` and bundled runtime
role bodies under `agent-teams-contract/references/*.md` (and
`ship-check-contract/references/*.md`) with zero hooks. Run
`python3 install.py --harness codex` if you also want native
`~/.codex/agents/*.toml` subagents (`sandbox_mode = "read-only"` /
`"workspace-write"`) and `~/.codex/AGENTS.md`.

### 4. Full 26-Harness Contract Installer (`python3 install.py`)

Clone the repo to wire the full contract, companions, aliases, skills, and
per-harness rendered subagents into any of the 26 supported harnesses:

```bash
git clone https://github.com/malikshi/lowheat.git lowheat
cd lowheat
```

One command wires the contract into every harness, with no hand-copied files:

```bash
python3 install.py                        # all supported harnesses, user scope
python3 install.py --dry-run              # show what would change
python3 install.py --check                # read-only drift check; exit 1 if stale
python3 install.py --check --harness fx   # one installed surface
python3 install.py --list-harnesses       # registry, binaries, config dirs
python3 install.py --detect               # installed vs missing
python3 install.py --harness auto         # only detected harnesses
python3 install.py --harness grok         # one harness
python3 install.py --scope project --root /path/to/repo   # commit with the repo
python3 install.py --scope project --root . --force       # replace a foreign AGENTS.md
python3 install.py --uninstall                            # remove a user install
python3 install.py --uninstall --scope project --root /path/to/repo
```

Each harness gets the shape it can actually read. User scope links; project
scope copies.

| Harness | User scope | Project scope |
|---|---|---|
| Claude Code | `~/.claude/{AGENTS,CLAUDE}.md`, companions, `skills/*`, `agents/*` | `AGENTS.md`, companions, `CLAUDE.md` |
| Codex | `~/.codex/AGENTS.md`, companions, `skills/*`, `agents/*.toml` | `AGENTS.md`, companions |
| Command Code | `~/.commandcode/AGENTS.md`, companions, `skills/*`, `agents/*` | `AGENTS.md`, companions |
| Grok | `~/.grok/AGENTS.md`, `~/.grok/rules/*.md`, `skills/*`, `agents/*` | `AGENTS.md`, companions, `.grok/rules/*.md` |
| OpenCode | `~/.config/opencode/AGENTS.md`, companions, `agents/*`; `.agents/skills` fallback | `AGENTS.md`, companions |
| Factory Droid | `~/.factory/AGENTS.md`, companions, `skills/*`, `droids/*` | `AGENTS.md`, companions |
| Kilo | `~/.config/kilo/AGENTS.md`, companions, `agents/*`; `.agents/skills` fallback | `AGENTS.md`, companions |
| Pi | `~/.pi/agent/AGENTS.md`, companions, `skills/*` | `AGENTS.md`, companions |
| Central `.agents` | `~/.agents/AGENTS.md`, companions, `skills/*` | `AGENTS.md`, companions |
| Cline | `~/.agents/AGENTS.md`, companions, `skills/*` | `AGENTS.md`, companions |
| Gemini CLI | `~/.gemini/GEMINI.md`, companions, `agents/*`; `.agents/skills` fallback | `GEMINI.md`, companions |
| Antigravity CLI (`agy`) | `~/.gemini/config/{AGENTS,GEMINI}.md`, companions, `skills/*` | `AGENTS.md`, companions. No `GEMINI.md` copy: `agy` caps each rule file at 24,000 bytes and shares a 20,000-token rules budget (`AGENTS.md` and every companion stay below 24,000 bytes so `AGENTS.md` loads intact without spending the token budget twice) |
| Crush | `~/.config/crush/CRUSH.md`, companions | `CRUSH.md`, companions |
| Qwen Code | `~/.qwen/QWEN.md`, companions | `QWEN.md`, companions |
| fx | `~/.fx/AGENTS.md`, companions as regular files, `~/.fx/skills/*` | `AGENTS.md`, companions |
| Hermes | `~/.hermes/skills/*`; project instructions only | `AGENTS.md`, companions |
| OpenClaw / claw | `~/.openclaw/workspace/AGENTS.md`, companions; `.agents/skills` fallback | `AGENTS.md`, companions |
| Jcode | `~/AGENTS.md`, companions, `~/.jcode/skills/*` | `AGENTS.md`, companions |
| OMP | `~/.omp/agent/AGENTS.md`, companions; `.agents/skills` fallback | `AGENTS.md`, companions |
| Forge | `~/forge/AGENTS.md`, companions, `~/forge/skills/*` | `AGENTS.md`, companions |
| Smelt | `~/.config/smelt/AGENTS.md`, companions, `~/.config/smelt/skills/*` | `AGENTS.md`, companions |
| Codewhale | `~/.codewhale/skills/*`; project instructions only | `AGENTS.md`, companions |
| Copilot CLI | `~/.copilot/copilot-instructions.md`; `.agents/skills` fallback | `AGENTS.md`, companions |
| Aider | `~/.aider.conf.yml` → reads project `CONVENTIONS.md` | `CONVENTIONS.md`, `.aider.conf.yml`, companions |
| Cursor | — (project only) | `AGENTS.md`, companions |
| Continue | — (project only) | `AGENTS.md`, companions, `.continue/rules/agents-contract.md` |

The Grok row is the one worth knowing: Grok scans standalone rule files and
does not expand imports, so its companions are written into `.grok/rules`.
Every other adapter receives the seven companions beside the contract or alias;
`AGENTS.md` names them by bare filename for on-demand reads.

**User scope normally links; project scope copies.** A user install symlinks the
contract, companions, and skills, so a `git pull` in the checkout re-syncs what
every harness reads; Grok's rules directory is refreshed on each installer run.
`fx` is the exception: it refuses symlinked instructions and linked skill
directories, so its adapter writes regular files and a real skill copy. A project
install writes real files, because its output is committed: a symlink into the
installing machine's checkout resolves to nothing on a teammate's clone.

A broken symlink contributes nothing and fails silently — every linked or copied
file is verified before the run reports success, and directory trees and rules
files are verified after write. A re-run reports `unchanged` for files, trees,
and unchanged mirror bytes.

User scope requires `--home` to exist and be a directory; project scope requires
`--root` to be an existing directory that does not overlap the lowheat checkout,
because that would overwrite or duplicate `contract/` sources.

**Nothing is overwritten by accident.** The installer refuses to replace any
existing file whose contents differ from the contract — a project's own
`AGENTS.md`, a hand-written `.grok/rules/RTK.md`, or a real skill directory —
and exits 1 without touching it. `--force` replaces it outright; copy anything
you want to keep before running it. Project scope also refuses to run against
the lowheat checkout itself, where it would duplicate `contract/` back into the
repo root.

**Uninstall reverses a selected install without touching user state.**
`--uninstall` walks the same per-harness plan and removes only paths it can
prove the installer wrote: a symlink resolving to the checkout, a copied file
whose bytes still match its source, a copied skill tree that matches file for
file, or a rendered agent whose body is unchanged. A user-edited agent, a
foreign symlink, a modified project file, or a skill tree with extra files is
reported as `kept` and left in place. `--dry-run` reports every decision
without writing, and the installer's mirrors under `.agents/skills` are never
removed.

### Project rules (`RULES.md`)

An installed contract is read-only project infrastructure. Keep cross-file
agent rules in the project's own `RULES.md`, never in the installed `AGENTS.md`
or a companion. One current line per invariant, with an owning path or test; no
dates, attempts, or session history. File-local constraints stay in CodeDNA
`rules:`. `RULES.md` is optional and is never installed by lowheat. It is
project-specific: it narrows the generic contract and never relaxes the approval
gates (commit and push approval, secrets, destructive operations), while harness
safety and the user's current request stay above it.

### Verifying installed surfaces

A user install is a snapshot: editing `contract/` or the skills leaves every
installed copy stale until the installer runs again. `Contract-Version` carries
a date and a revision (`YYYY-MM-DD.N`); bump the revision for every change to
any installed surface, companions included. `--check` compares bytes, so it
also catches companion, mirror, and plugin-agent drift that a version comparison
misses. `--check` is read-only and exits 1 on any missing, stale, or
conflicting selected path:

```bash
python3 install.py --check --harness fx    # exit 0 = matches, 1 = drift
python3 install.py --check                 # every harness, user scope
```

Refresh only after reviewing the report; `--force` replaces mismatched files and
directories, including a stale copied skill. Run `--check` after every contract
or skill edit and before relying on an installed skill. Restart the harness or
session after a refresh: instruction files and skill metadata are snapshotted at
session start, so a running agent keeps the old copy.

An older release shipped a `delete-comment` skill and `comment_budget.py`
script (now folded into `codedna.md` prose), and earlier pre-v1.0.0 commits used
unprefixed names (`agent-teams`, `ship-check`, `session-continuity`) before
aligning on the `*-contract` namespace. `install.py` only manages active skills
under `.agents/skills`, so remove any leftover symlinks or `~/.fx/skills/*`
copies from earlier installs manually.

### Keeping the mirrors in sync

`contract/` is the single source of truth. On every run, `install.py`
mechanically syncs all standalone skill `references/*.md` mirrors and Claude
Code plugin `agents/*.md` renders:

- `.agents/skills/agents-contract/references/` — `contract.md` (from
  `contract/AGENTS.md`), `commands.md` (from `contract/RTK.md`), and
  `codedna.md`, `semble.md`, `caveman.md`, `ponytail.md`, `loop.md`, `review.md`
  (from `contract/*.md`)
- `.agents/skills/agent-teams-contract/references/` — `builder.md`, `auditor.md`,
  `reviewer.md`, `review-finder.md` (from `contract/agents/*.md`), plus
  `loop.md` and `review.md`
- `.agents/skills/ship-check-contract/references/` — `builder.md`, `auditor.md`,
  `reviewer.md`, `review-finder.md` (from `contract/agents/*.md`), plus
  `review.md`
- `.agents/skills/session-continuity-contract/references/` — `loop.md` (from
  `contract/loop.md`)
- `agents/*.md` — Claude-rendered subagents (`reviewer.md`, `review-finder.md`,
  `auditor.md`, `builder.md`) generated from `contract/agents/*.md` for the
  Claude Code plugin

Do not edit skill `references/*.md` copies or `agents/*.md` by hand. Edit the
source under `contract/`, then re-run `python3 install.py`. To verify without
writing:

```bash
python3 install.py --check
cmp contract/AGENTS.md .agents/skills/agents-contract/references/contract.md
cmp contract/codedna.md .agents/skills/agents-contract/references/codedna.md
cmp contract/RTK.md .agents/skills/agents-contract/references/commands.md
```

Run the contract's own checks:

```bash
python3 .agents/skills/agents-contract/scripts/codedna_check.py . contract
python3 -m pytest tests
```

### Direct download (curl)

Prefer the channels above for skills, plugins, or the full repo; to pull
individual contract files without git, fetch them from `contract/` and write
them where the harness reads them — `AGENTS.md` and the companions side by side
in the project root, or the companions alone in `.grok/rules/`.

```bash
mkdir -p .grok/rules
for f in AGENTS.md codedna.md RTK.md semble.md caveman.md ponytail.md loop.md review.md; do
  curl -fsSL "https://raw.githubusercontent.com/malikshi/lowheat/main/contract/$f" -o "$f"
done
for f in codedna.md RTK.md semble.md caveman.md ponytail.md loop.md review.md; do
  cp "$f" ".grok/rules/$f"
done
```

That reproduces what `install.py --scope project` does for the contract files,
so prefer the installer for the per-harness layout and cleanup.

## Layout

| Path | Purpose |
|---|---|
| `install.py` | Adapter-driven installer — installs, removes, or checks the contract, companions, aliases, and skills across 26 harnesses, renders subagents per harness, and syncs skill `references/*.md` mirrors and plugin `agents/*.md` renders |
| `.claude-plugin/{plugin.json,marketplace.json}` | Claude Code plugin and marketplace manifests — ships `.agents/skills` and `agents/*.md`, zero hooks |
| `.codex-plugin/plugin.json` | Codex plugin manifest — ships `.agents/skills/` and bundled runtime role references, zero hooks |
| `.agents/plugins/marketplace.json` | Codex plugin marketplace catalog entry for `lowheat` |
| `agents/*.md` | Claude-rendered subagents (`reviewer`, `review-finder`, `auditor`, `builder`) synced by `install.py` from `contract/agents/*.md` (do not edit directly) |
| `contract/AGENTS.md` | Canonical thin contract for software engineering and general work — operating principles, Work Loop, engineering standards, execution & delivery, environment |
| `contract/codedna.md` | Full CodeDNA convention — module headers, function annotations, inline rules, checker behaviour, comment audit |
| `contract/RTK.md` | RTK command reference — decision rule, fidelity zones, and the full CLI catalogue |
| `contract/semble.md` | Semble code-search reference — discovery ladder, MCP + `semble-search` subagent, CLI verbs, caveats |
| `contract/caveman.md` | Caveman opt-in terse reply-mode reference — voice rules, modes, clarity guards, commit and review formats |
| `contract/ponytail.md` | Ponytail posture reference — ladder, never-cut floor, CodeDNA shortcuts, levels, and disclosure line |
| `contract/loop.md` | Unit-loop companion — machine check, unit cards, bounded retries, deterministic merge, failure returns, undo gates |
| `contract/review.md` | Review companion — agreement engine, five-element refutation, finding report, fresh independent rounds, triage, stopping rule |
| `contract/agents/reviewer.md` | Canonical ship-gate subagent definition (`read-only`) — never saw the build, owns the verdict; rendered per harness by `install.py` |
| `contract/agents/review-finder.md` | Canonical one-flow defect-hunt subagent (`read-only`) — dispatched once per complete flow during fan-out; rendered per harness |
| `contract/agents/builder.md` | Canonical autonomous unit implementer (`workspace-write`) — executes one bounded unit card inside `WRITES:` with TDD or rubric checks, never commits; rendered per harness |
| `contract/agents/auditor.md` | Canonical repo/spec specialist (`read-only`) — `intended-vs-implemented`, `security-static`, `performance-static`, and `release-gate` checks; rendered per harness |
| `contract/aider.conf.yml` | Aider config that reads the project `CONVENTIONS.md` alias |
| `contract/continue.md` | Continue project rule that points at `AGENTS.md` and its companions |
| `.agents/skills/agents-contract/SKILL.md` | Mandatory session-bootstrap skill and orchestration router across companions, workflow skills, and canonical subagents |
| `.agents/skills/agent-teams-contract/SKILL.md` | Autonomous native subagent delegation, context firewall, mechanical `WRITES:` gates, and 3-model verification panels |
| `.agents/skills/ship-check-contract/SKILL.md` | Autonomous shipping pipeline with read-only vs write stage routing (docs, derived tests, static audits, bounded remediation, `GO`/`NO-GO` Ship Packet) |
| `.agents/skills/session-continuity-contract/SKILL.md` | Autonomous in-flight tracking, verified git resume, handover packets, and step-7 retro into `RULES.md`/CodeDNA without tracked ledgers |
| `.agents/skills/{agents-contract,agent-teams-contract,ship-check-contract,session-continuity-contract}/references/*.md` | Standalone byte-identical mirrors of `contract/*.md` and `contract/agents/*.md`, synced automatically by `install.py` (do not edit directly) |
| `.agents/skills/agents-contract/scripts/codedna_check.py` | CodeDNA checker — L1 header drift + out-of-contract comment content, 98 file suffixes, line-numbered (read-only). Skips tool-owned directories (`.claude`, `.codex`, `.commandcode`, editors) at any depth below the scanned path; `--exclude NAME` skips one more |
| `docs/adr/` | Architecture Decision Records — one decision per file, `0000-template.md` to start |
| `tests/test_codedna_check.py` | Tests for the checker (`python3 -m pytest tests`) |
| `tests/test_install.py` | Tests for the adapter registry, per-harness install shapes, Grok rules rendering, skill links, plugin agent renders, and all skill mirrors |
| `tests/test_docs.py` | Tests for contract thinness, version line, named companions, plugin manifests, standalone skill mirrors, and reference paths |
| `HARNESSES.md` | Supported harnesses, plugin & skills distribution, install surfaces, verified versions, and smoke-test status |
| `bench/discovery_tokens.py` | Code-discovery token benchmark — semble vs `rtk grep` vs native grep+read (`python3 bench/discovery_tokens.py <corpus>`) |
| `tests/test_discovery_tokens.py` | Tests for the benchmark helpers |
| `pyproject.toml` | pytest paths and the 80% coverage floor |
| `LICENSE` | MIT |

## Contract structure

`contract/AGENTS.md` is the thin cross-agent core for engineering and general
work. Its six top-level sections:

| Section | Covers |
|---|---|
| How to use this file | Task → section/skill/subagent router, companion table, canonical subagent dispatch, precedence, session bootstrap, staleness check |
| Operating Principles | Task sizing (`trivial`/`small`/`medium`/`large`), think before acting, smallest complete change, verify don't assume, context curation, confusion protocol, operations discipline |
| The Work Loop | 7-step delivery loop, each ending with a verify gate, plus the required compliance record; unit mechanics in `loop.md` |
| Engineering Standards | Definition of Done, Verification, Coding Style, CodeDNA summary, Testing Requirements, Security Guidelines (universal verification & accuracy rules apply to general work) |
| Execution & Delivery | Command Style, Communication Style (concise plain prose default, opt-in `caveman`), Git Workflow, Code Review Standards |
| Environment & Source Repositories | Installed plugins / skills, knowledge capture, sources |

The companions hold the detail the core points to: `codedna.md` for annotations,
`RTK.md` for command fidelity and catalogue, `semble.md` for discovery,
`caveman.md` for the opt-in terse reply mode, `ponytail.md` for scope discipline,
`loop.md` for the unit-level execution loop, and `review.md` for review and ship
gates.

## Canonical subagents

Autonomous delegation, audits, and independent review run on the harness's own
subagents, never on a second CLI. `contract/agents/` holds four canonical
markdown definitions — `reviewer` (`read-only`), `review-finder` (`read-only`),
`auditor` (`read-only`), and `builder` (`workspace-write`) — and `install.py`
renders each into the shape and access profile the harness loads:

| Harness | Agent directory | File shape (`read-only` / `workspace-write`) |
|---|---|---|
| Claude Code | `~/.claude/agents/` (or plugin `agents/*.md`) | frontmatter comma tool list (`Bash, Read, Grep, Glob` vs `+ Edit, Write`) |
| Codex | `~/.codex/agents/` | TOML with `developer_instructions` and `sandbox_mode = "read-only"` or `"workspace-write"` |
| Command Code | `~/.commandcode/agents/` | frontmatter tool ids (read-only vs `+ write_file, edit_file`) |
| Grok | `~/.grok/agents/` | frontmatter YAML `tools:` (`bash, read_file, grep_search, list_dir` + `disallowedTools: [search_replace]` vs `+ search_replace`) |
| OpenCode, Kilo | `~/.config/{opencode,kilo}/agents/` | `mode: subagent` plus permission block (`edit: deny` vs `edit: allow`) |
| Factory Droid | `~/.factory/droids/` | frontmatter `tools:` array (`Read, LS, Grep, Glob, Execute` vs `+ Edit, Create`) |
| Gemini CLI | `~/.gemini/agents/` | YAML tool list (`run_shell_command, read_file` vs `+ write_file, replace`) |

Read-only verification (`reviewer`, `review-finder`, and `auditor`) can be
widened to a model panel: the same definition body and the same brief
dispatched to three models in one turn with per-run model overrides, never by
pinning `model:` in a rendered definition (which would collapse the panel to
that one model). `builder` runs single-model per unit card on strictly disjoint
`WRITES:` paths. `review.md` → Model panel and `.agents/skills/agent-teams-contract/SKILL.md`
hold the rules for dispatch, isolation, reading the spread, and counting a panel
as one round.

Read-only shapes grant no edit or write tool, and how far that is enforced
differs per harness (`HARNESSES.md` → "How far a `read-only` profile is
enforced"). Codex adds a real sandbox; Grok enforces its `tools:` allowlist but
fails open when it cannot map an id, so the rendered list uses Grok's own names
(`bash`, `read_file`, `grep_search`, `list_dir`) plus `disallowedTools:
[search_replace]` — a stale `tools: shell_command, read_file, grep, glob` header
silently leaves `write_file` available. Factory Droid takes a category string or
an array, never a comma-separated string: the array is `Read, LS, Grep, Glob,
Execute`, because the built-in `read-only` category omits `Execute` and a
reviewer needs shell for `git log`/`git diff`. That trades Factory's "never
above Low autonomy" clamp for a reviewer that can read a git range; `Execute`
is unsandboxed there, so writes stay instruction-only. `workspace-write` shapes
grant file edit/write tools for bounded `builder` units while the agent body
forbids git commits, pushes, and edits outside `WRITES:`. OpenCode and Kilo set
`edit: deny` with `bash: allow`, so shell writes are unsandboxed there. Where
shell is unsandboxed, the agent body's instruction is the control and a round
names which controls were enforced vs instruction-only. Agents are written,
never linked: the bytes differ per harness, and they are a user-scope surface —
no project agent directory is assumed; `install.py` also renders Claude's
plugin copies into `agents/*.md` and mirrors all four canonical bodies into
`.agents/skills/agent-teams-contract/references/` and `.agents/skills/ship-check-contract/references/`
so standalone skill installs, Codex plugin installs, and harnesses without an
agent directory (`agy`, Pi, Cline, `fx`) still have byte-identical role
definitions on disk. A file whose instructions you edited, or whose frontmatter
you extended, belongs to you and is refused unless `--force`; a header-only
difference from an earlier release upgrades in place, and the refusal message
says so.

## Required binary: RTK

`RTK.md` documents the [RTK](https://github.com/rtk-ai/rtk) CLI proxy, which
compresses shell command output before it reaches the LLM context window.
Upstream install options:

```bash
brew install rtk                 # Homebrew
winget install rtk-ai.rtk        # Windows
curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh | sh
cargo install --git https://github.com/rtk-ai/rtk
```

Confirm the binary:

```bash
rtk --version    # should print 1.3.0 or newer — the catalogue is verified against 1.3.0
```

> The crates.io package named `rtk` is a different project (Rust Type Kit) —
> install from the GitHub repository above. RTK is optional but recommended: if
> `rtk` is not on PATH, agents run commands normally and skip the token
> optimization — work is never blocked on it, and the Command Style rules apply
> `rtk` by hand. Run `rtk --help` for your build's command list.

## Instruction-only enforcement

`AGENTS.md` states the Command Style and discovery rules. No harness hook
rewrites or refuses a command — and both the Claude Code and Codex plugins ship
zero hooks: the agent invokes RTK and the semble ladder itself. The
instructions are the only enforcement surface.

An older release shipped a contract hook that rewrote shell commands and
refused native searches. It is gone. Hooks installed by that release point at a
deleted script and fail open; remove those entries from harness settings
manually. The deny-budget cache, if present, is `~/.cache/lowheat-hooks`.

## Text-only companions: caveman and ponytail

`AGENTS.md` defaults to **concise plain prose** (answer first, short direct
sentences, verbatim code/paths/numbers/negations) and carries `ponytail.md`'s
scope ladder and `caveman.md`'s **opt-in** terse reply triggers (`caveman mode`,
`be brief`, `less tokens`, `caveman ultra`; off with `stop caveman` or
`normal mode`). Both are pure-text adaptations built into the contract with no
extra install. Switch ponytail posture levels in plain text with `ponytail lite`,
`ponytail full` (default), or `ponytail ultra`; full rules live in
`contract/caveman.md` and `contract/ponytail.md`.

## Code discovery: semble

[`semble`](https://github.com/MinishLab/semble) is an MCP code-search server
(with a dedicated `semble-search` subagent and CLI fallback) that locates code
by intent and returns ranked chunks with file and line. It is the top of the
discovery ladder in `AGENTS.md` → Command Style → **Discovery ladder**:
semble MCP → semble subagent/CLI → `rtk grep` → native Grep/Glob. Each absent
rung drops to the next; discovery is never blocked on an install.

Semble is a **discovery** aid, not a replacement for the native tools. Use
direct MCP `search` / `find_related` for fast targeted lookups, offload broad
or multi-hop exploration to the `semble-search` subagent (`semble_search` in
Codex), then read target files directly; keep native Read/Grep/Glob for exact
`line:content`, all occurrences of a literal string, and lossless reads.

The MCP tool name depends on the harness: `mcp__semble__search` on Claude Code
and Command Code, `semble__search` on Grok (no `mcp__` prefix; direct or via
`search_tool` → `use_tool`, and retry once if the server handshake is still
finishing on the first prompt), or the lazy `semble` MCP server on Antigravity
CLI. Calling the wrong name fails with `Tool not found`.

Install (optional):

```bash
uv tool install "semble[mcp]"                                # or: pipx install "semble[mcp]"
semble install --agent claude --type mcp subagent -y         # MCP server + semble-search subagent
semble search "firewall install" . --max-snippet-lines 10    # CLI fallback
```

Pass `--type mcp subagent` with `lowheat` so `semble` does not inject duplicate
instruction blocks into `AGENTS.md` / `CLAUDE.md`. The CLI subcommand for
related code is `find-related` (`find_related` as an MCP tool). The index
builds on first run and is cached under `~/.cache/semble`; `semble clear index`
(or `semble clear orphans`) cleans it, and `semble savings` reports token
savings. Verified against semble 0.8.0.

### Benchmark

`bench/discovery_tokens.py` measures tokens *an agent ingests* per query across
the ladder, with `tiktoken` when installed (`bytes/4` otherwise). A historical
run on an external ~466-file Python corpus (not vendored here) measured
**semble ~99.5% and `rtk grep`+read ~28%** below native grep+read. `rtk read`
was excluded on purpose: it is byte-identical to `cat`, so it has no token
advantage — the measured savings come from `rtk grep`. The built-in query set
targets that corpus; pass `--query TEXT` or `--query TEXT=KEYWORD` for another
corpus. If it has no conventional source directories, the bench falls back to
its non-hidden top-level entries, including root files.

```bash
python3 bench/discovery_tokens.py /path/to/repo --query "renew user" --query "vpn api=zivpn"
```

## Operating contract sources

`AGENTS.md` adapts material from:

| Source | Contribution |
|---|---|
| [`rtk-ai/rtk`](https://github.com/rtk-ai/rtk) | RTK CLI and command catalogue — the token-optimized proxy wrapped by Command Style |
| [`JuliusBrussee/caveman`](https://github.com/JuliusBrussee/caveman) | Opt-in terse reply mode — voice rules, clarity guards, commit and review formats (concise plain prose stays the default) |
| [`DietrichGebert/ponytail`](https://github.com/DietrichGebert/ponytail) | Ponytail scope ladder — smallest complete change, root-cause fixes, levels, and disclosure line |
| [`jbarbier/CLAUDE.md`](https://github.com/jbarbier/CLAUDE.md) | Operating-contract influence — complete real fixes, search before building, verify before completion |
| [`multica-ai/andrej-karpathy-skills`](https://github.com/multica-ai/andrej-karpathy-skills) | Karpathy behavioral guidelines — think before acting, simplicity first, surgical changes |
| [`affaan-m/ECC`](https://github.com/affaan-m/ECC) | Rule packs for coding style, security, testing, git workflow, code review |
| [`phuryn/product-engineering`](https://github.com/phuryn/product-engineering) | `code-review`, `independent-review`, `agent-teams`, `ai-shipping`, and `agent-harness` cores — adapted into autonomous native subagents (`reviewer`, `review-finder`, `builder`, `auditor`) and workflow skills (`agent-teams-contract`, `ship-check-contract`, `session-continuity-contract`) with zero external CLI calls |
| [`Larens94/codedna`](https://github.com/Larens94/codedna) | CodeDNA source-annotation convention — hand-applied; lowheat ships its own read-only checker |

## License

MIT — see [`LICENSE`](./LICENSE).
