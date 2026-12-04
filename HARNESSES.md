# Harness support

Verified on 2026-10-31 against the binaries installed on the build host. Detection
is advisory; a green row means the installer emitted the paths, not that a live
session authenticated and loaded them. Installer changes after that date are
covered by the test suite, not by a live harness session.

On harnesses that scan a rules directory, every companion loads at session start
and cannot be unloaded; the companion table in `AGENTS.md` routes attention
there instead of controlling what is loaded.

Autonomous delegation, audits, and independent review run on the harness's own
subagents. `install.py` renders `contract/agents/{reviewer,review-finder,auditor,builder}.md`
into the agent directory below, in that harness's file shape and access profile
(`read-only` or `workspace-write`: markdown frontmatter, Codex TOML, Gemini tool
list, opencode permission block). A harness with no agent directory gets no
agent files and falls back to runtime subagents. The eight agent directories
below were read on 2026-11-24; the rest either expose no agent directory or were
not checked. Every skill under `.agents/skills/*` (`agents-contract`,
`agent-teams-contract`, `ship-check-contract`, `session-continuity-contract`)
installs automatically into each harness's skill directory or central
`.agents/skills`.

How far a `read-only` profile is *enforced* differs, and the renderer follows
each format's own vocabulary rather than assuming one:

| Harness | Read-only control | Enforced? |
|---|---|---|
| Codex | `sandbox_mode = "read-only"` | yes, sandbox |
| Grok | `tools:` allowlist of Grok's own ids + `disallowedTools` | yes, but **fails open**: an id it cannot map keeps the full toolset, so only Grok names (`bash`, `read_file`, `grep_search`, `list_dir`) are emitted |
| Factory Droid | `tools:` array of exact ids | yes, load-time validation; the array includes `Execute` because the `read-only` category omits it |
| OpenCode, Kilo | `permission: edit: deny` | edits only; `bash: allow` is unsandboxed |
| Claude, Command Code | tool list without edit tools | tool list only; shell is unsandboxed |
| Gemini | `tools:` list without `write_file`/`replace` | tool list only; shell is unsandboxed |

Where shell is unsandboxed, the agent body's instruction is the control and a
review round names which controls were enforced vs instruction-only.

Node `24.22.1` is installed at `/opt/node-v24.22.1` and linked from
`/usr/local/bin`; the Debian `/usr/bin/node` `24.21.0` remains as a fallback.

| Harness | Tier | Global surface | Project surface | Binary / status |
|---|---|---|---|---|
| Claude Code | native | `~/.claude/{AGENTS,CLAUDE}.md`, companions, `skills/*`, `agents/*` | `AGENTS.md`, `CLAUDE.md`, companions | installed; headless smoke timed out |
| Codex | native | `~/.codex/AGENTS.md`, companions, `skills/*`, `agents/*.toml` | `AGENTS.md`, companions | `0.166.0`; headless smoke timed out |
| Command Code | native | `~/.commandcode/AGENTS.md`, companions, `skills/*`, `agents/*` | `AGENTS.md`, companions | installed; smoke returned `2026-10-31` |
| Grok | native | `~/.grok/AGENTS.md`, `~/.grok/rules/*.md`, `skills/*`, `agents/*` | `AGENTS.md`, companions, `.grok/rules/*.md` | installed; smoke returned `2026-10-31` |
| OpenCode | native | `~/.config/opencode/AGENTS.md`, companions, `agents/*`; `~/.agents/skills` fallback | `AGENTS.md`, companions | installed; smoke returned `2026-10-31` |
| Factory Droid | native | `~/.factory/AGENTS.md`, companions, `skills/*`, `droids/*` | `AGENTS.md`, companions | installed; not smoke-tested |
| Kilo | native | `~/.config/kilo/AGENTS.md`, companions, `agents/*`; `~/.agents/skills` fallback | `AGENTS.md`, companions | installed; not smoke-tested |
| Pi | native | `~/.pi/agent/AGENTS.md`, companions, `skills/*` | `AGENTS.md`, companions | installed; not smoke-tested |
| Cline | native | `~/.agents/AGENTS.md`, companions, `skills/*` | `AGENTS.md`, companions | installed; not smoke-tested |
| Central `.agents` | agents | `~/.agents/AGENTS.md`, companions, `skills/*` | `AGENTS.md`, companions | shared fallback; `--harness agents` |
| Gemini CLI | agents | `~/.gemini/GEMINI.md`, companions, `agents/*`; central `.agents/skills` | `GEMINI.md`, companions | `0.66.0`; auth missing |
| Antigravity CLI (`agy`) | agents | `~/.gemini/config/{AGENTS,GEMINI}.md`, companions, `skills/*` | `AGENTS.md`, companions (no `GEMINI.md` copy) | `1.5.16`; live session verified. **Caps each rule file at 24,000 bytes** and shares a 20,000-token rules budget, demoting over-budget rules to path pointers. `contract/AGENTS.md` and every companion now stay under 24,000 bytes so `agy` loads the full core contract intact, and `skills/` loads progressively uncapped. |
| Crush | agents | `~/.config/crush/CRUSH.md`, companions | `CRUSH.md`, companions | `v0.99.0`; API key rejected |
| Cursor | agents | UI-managed | `AGENTS.md`, companions | config present; binary not installed |
| Continue | alias | — (project only) | `AGENTS.md`, companions, `.continue/rules/agents-contract.md` | `cn` `1.5.47`; smoke request failed (interceptor error) |
| Aider | alias | `~/.aider.conf.yml` reads project `CONVENTIONS.md` | `CONVENTIONS.md`, `.aider.conf.yml`, companions | `0.86.2`; not smoke-tested |
| Qwen Code | alias | `~/.qwen/QWEN.md`, companions | `QWEN.md`, companions | `0.26.4`; auth missing |
| fx | agents | `~/.fx/AGENTS.md`, companions (regular files), `~/.fx/skills/*` | `AGENTS.md`, companions | `0.0.16`; smoke returned `2026-10-31` |
| Hermes | agents | `~/.hermes/skills/*`; project instructions only | `AGENTS.md`, companions | `v0.21.5`; not smoke-tested |
| OpenClaw / claw | agents | `~/.openclaw/workspace/AGENTS.md`, companions; `~/.agents/skills` fallback | `AGENTS.md`, companions | `2026.10.9`; headless smoke timed out before output |
| Jcode | agents | `~/AGENTS.md`, companions, `~/.jcode/skills/*` | `AGENTS.md`, companions | `v0.81.5`; smoke hit provider balance 402 |
| OMP | agents | `~/.omp/agent/AGENTS.md`, companions; `~/.agents/skills` fallback | `AGENTS.md`, companions | `v18.12.3`; smoke returned `2026-10-31` |
| Forge | agents | `~/forge/AGENTS.md`, companions, `~/forge/skills/*` | `AGENTS.md`, companions | `2.14.0`; not smoke-tested |
| Smelt | agents | `~/.config/smelt/AGENTS.md`, companions, `~/.config/smelt/skills/*` | `AGENTS.md`, companions | `v0.6.5`; not smoke-tested |
| Codewhale | agents | `~/.codewhale/skills/*`; project instructions only | `AGENTS.md`, companions | `0.10.2`; not smoke-tested |
| Copilot CLI | agents | `~/.copilot/copilot-instructions.md`; `~/.agents/skills` fallback | `AGENTS.md`, companions | `1.0.105`; not smoke-tested |

## Plugin & Skills Distribution

Verified on 2026-12-03 alongside the 26-harness `install.py` surfaces below. All
three package channels read the single `.agents/skills/` tree synced from
`contract/` and ship zero hooks (instruction-only):

| Channel | Manifest / surface | Verified on | Ships | Notes |
|---|---|---|---|---|
| **Skills CLI (`npx skills` / `skills.sh`)** | `.agents/skills/*` (`agents-contract`, `agent-teams-contract`, `ship-check-contract`, `session-continuity-contract`) | 2026-12-03 (`npx skills` discovery) | All 4 self-contained skills + bundled `references/*.md` mirrors | Full (`npx skills add malikshi/lowheat`) or single-skill (`--skill <name>`) installs carry every referenced companion/role file with zero dead links |
| **Claude Code Plugin** | `.claude-plugin/{plugin.json,marketplace.json}` + `agents/*.md` | Claude Code `2.1.334` (`claude plugin validate --strict` and `--profile directory`) | All 4 skills (`./.agents/skills`) + 4 rendered subagents (`reviewer`, `review-finder`, `auditor`, `builder`), zero hooks | One-step `/plugin install lowheat --marketplace malikshi/lowheat` (or marketplace add + `/plugin install lowheat@lowheat`); `agents/*.md` synced by `install.py` from `contract/agents/*.md` |
| **Codex Plugin** | `.codex-plugin/plugin.json` + `.agents/plugins/marketplace.json` | `codex-cli 0.172.0` | All 4 skills (`./.agents/skills/`) + bundled runtime role bodies (`agent-teams-contract/references/*.md`, `ship-check-contract/references/*.md`), zero hooks | Install via `codex plugin marketplace add https://github.com/malikshi/lowheat` + `codex plugin add lowheat@lowheat`. Native `~/.codex/agents/*.toml` subagents (`sandbox_mode`) stay on `python3 install.py --harness codex` |

## Not installed

- **Windsurf** — GUI-managed; no CLI install or stable global file to test.

## Central fallback

`~/.agents/AGENTS.md` and `~/.agents/skills` are the shared fallback emitted by
the explicit `.agents` adapter and shared with Cline; `--harness auto` selects
them. OpenCode, Kilo, Gemini CLI, OpenClaw, OMP, and Copilot CLI wire their
skills through `~/.agents/skills` (`central_skills`), while Smelt, Codewhale,
and `fx` also install to their own `skills/` directories (`fx` requires real
copies under `~/.fx/skills/*`, because it refuses symlinked rule files and
linked skill directories).

## Commands

```bash
python3 install.py --list-harnesses
python3 install.py --detect
python3 install.py --check --harness fx
python3 install.py --harness auto
python3 install.py --scope project --root /path/to/repo
python3 install.py --uninstall --harness fx
```

The installer refuses foreign files, replaces them with `--force`, and reports
`unchanged` on an idempotent re-run. `--uninstall` reverses the selected user or
project install, removing only paths it owns and reporting user-owned files as
`kept`. `--check` is read-only and exits 1 on stale or missing selected paths.
Restart the harness after a refresh: instruction and skill metadata load at
session start, and most harnesses re-scan agent files each turn.
