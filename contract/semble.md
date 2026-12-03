# Semble — instant local code search for agents

Normative summary: `AGENTS.md` → Command Style → Discovery ladder. This file
holds the full reference.

Semble is an MCP code-search server (with a dedicated `semble-search` subagent
and CLI fallback) that locates code by intent and returns ranked chunks with
file path and line numbers. Upstream:
[`MinishLab/semble`](https://github.com/MinishLab/semble). Verified against
**semble 0.8.0** — run `semble -V` for your build, and treat anything missing
from `semble --help` as unsupported.

## The one rule: discovery first, reading native

Semble answers *where* something lives in a fraction of the tokens grep+read
costs. It returns top-k ranked chunks, not every literal match, and snippets
are truncated to a line budget.

- Write queries using function/class names or behavior descriptions, not error
  messages.
- Call `search` once, then navigate directly to the returned `file_path` and
  line with native Read — do not grep for the same content again.
- Keep native Grep for exact `line:content` and *every* occurrence of a
  literal string (e.g. all callers before a rename).
- Semble is never a substitute for reading the code before editing.

## The ladder

Locating code is not reading it. Take the first rung that fits the query:

1. **Semble MCP** — direct `search` / `find_related` when the MCP server is
   connected. Warm in-memory model and LRU index cache (up to 10 indexes);
   fastest for targeted lookups. Tool naming is harness-specific:
   `mcp__semble__search` (Claude Code, Command Code), `semble__search` (Grok,
   no `mcp__` prefix; direct or via `search_tool` → `use_tool`; a still-starting
   server can miss the first prompt, so retry once before treating it as
   absent), or the lazy `semble` MCP server (`search` / `find_related` on
   Antigravity CLI).
2. **Semble subagent / CLI** — use the installed `semble-search` subagent
   (`semble_search` in Codex; skill `semble-search` via a runtime subagent on
   Antigravity) to offload broad, multi-hop, or multi-repo exploration so
   intermediate chunks stay out of the main context, or run
   `semble search "<query>" . --max-snippet-lines 10` directly when MCP is
   unavailable.
3. **`rtk grep`** — lossy survey for "which files mention X" cheaply, not
   exhaustive matches.
4. **Native Grep/Glob** — correctness floor: exact `line:content`, every
   occurrence, no caps. Always available, never lossy.

A missing rung drops to the next; discovery is never blocked on an install.

## MCP vs `semble-search` subagent

Pair this contract with `semble install --agent <agent...> --type mcp subagent -y`
(skip `--type instructions` and `--type skill` so `semble` does not inject
duplicate blocks into `AGENTS.md` / `CLAUDE.md`).

| Need | Use | Why |
|---|---|---|
| Single targeted lookup ("where is X implemented?") | Semble MCP `search` | Sub-second warm model; direct `file_path:line` with zero subagent overhead |
| Related implementations, callers, or tests for a known hit | Semble MCP `find_related` | Pass `file_path` + 1-indexed `line` from a prior `search` result |
| Broad / multi-hop / multi-repo exploration | `semble-search` subagent | Keeps multi-query search output out of main context; returns distilled locations |
| Every occurrence of a literal string | Native Grep | Semble is top-k, not match-complete |
| Exact `line:content` to read or edit | Native Read / Grep | Lossless (`rtk read` equals `cat`) |
| Rough file survey without semble | `rtk grep` | Compact lossy survey |

The upstream `semble-search` subagent executes `semble` over the CLI (shell +
Read, falling back to `uvx --from "semble[mcp]==0.8.0" semble` if not on
`PATH`), so prefer direct MCP for single lookups and reserve the subagent for
exploratory multi-query work. `semble-search` is for discovery only — never
for edits or replacing this contract's verification subagents (`reviewer`,
`review-finder`, `auditor`).

## MCP tools

- **`search(query, repo, top_k=5, max_snippet_lines=10, content=None)`** —
  `repo` accepts a local directory path, an explicit `https://`/`http://` git
  URL (never guess URLs), or a list of paths/URLs to search related repos
  together (multi-repo results prefix `file_path` with the repo name and return
  a `repos` map).
- **`find_related(file_path, line, repo, top_k=5, max_snippet_lines=10, content=None)`** —
  pass `file_path` and 1-indexed `line` from a prior `search` result with the
  same `content` scope.
- **`max_snippet_lines`:** defaults to **`10`** on MCP (signature + first body
  lines), `0` = path and line range only, `None` = full chunk.
- **`content`:** single enum `"code"`, `"docs"`, `"config"`, or `"all"` (when
  omitted, uses the server's configured `--content`, default `code`).
- **Shared server:** bare `semble` starts the MCP server over stdio;
  `semble --http --port 8000` serves streamable HTTP on localhost so multiple
  agents can share one warm server (`SEMBLE_MCP_IDLE_TIMEOUT` sets idle index
  eviction in seconds; `0` = never).

## CLI

```bash
semble search "how is auth validated" . --max-snippet-lines 10
semble find-related src/auth.py 42 . --max-snippet-lines 10
semble search "deployment guide" . --content docs
semble search "database host port" . --content config
semble search "invoice endpoint" ./service-a ../service-b
```

| Verb | Does |
|---|---|
| `search <query> [path...]` | Search one or more local paths / `https://` git URLs (default `.`) |
| `find-related <file> <line> [path...]` | Code similar to a known 1-indexed location |
| `file-types [--content TYPE...]` | List indexed extensions per content type (default `all`) |
| `savings` | Token savings and usage stats |
| `clear {all,index,savings,orphans}` | Clear cached indexes (`index`), stats (`savings`), deleted-path indexes (`orphans`), or both (`all`) |
| `install` / `uninstall` | Configure or remove semble integrations across coding agents |

Shared query flags (`search` and `find-related`): `-k/--top-k N` (default `5`),
`--max-snippet-lines N` (**defaults to full chunk on CLI**, unlike MCP's `10`;
pass `10` for concise hits or `0` for paths only), `--format json|text`
(default `json`), `--content TYPE [TYPE ...]` (space-separated `code`, `docs`,
`config`, `all`; default `code`).

> CLI verb is `find-related` (hyphen); MCP tool is `find_related` (underscore).
> If `semble` is not on `PATH`, run `uvx --from "semble[mcp]==0.8.0" semble ...`.

## Install

```bash
uv tool install "semble[mcp]"                                # or: pipx install "semble[mcp]"
semble install --agent claude codex --type mcp subagent -y   # MCP + subagent only
```

`--type` requires `--agent` and accepts `mcp`, `instructions`, `subagent`,
`skill`, or `all` (omitting `--type` installs `mcp`, `instructions`, and
`subagent`). With this contract, pass `--type mcp subagent` so `semble` does
not write duplicate `<!-- SEMBLE_START -->` blocks into `AGENTS.md` /
`CLAUDE.md`. Indexes build on first run and cache under `~/.cache/semble`
(`$XDG_CACHE_HOME/semble` on Linux; `~/Library/Caches/semble` on macOS); clean
up with `semble clear index` or `semble clear orphans`.

## Caveats

- **CLI reloads the model every call.** The disk cache avoids re-indexing, not
  model reload (~1.5–4s per CLI invocation). MCP pays model load once per
  session, which is why direct MCP is rung 1 and the CLI-backed `semble-search`
  subagent is reserved for multi-step exploration.
- **MCP vs CLI snippet default.** MCP defaults `max_snippet_lines=10`; CLI
  defaults to full chunks, so pass `--max-snippet-lines 10` on CLI calls.
- **`clear` requires a target.** Bare `semble clear` exits 2 — pass `index`,
  `orphans`, `savings`, or `all`.
- **Top-k, not exhaustive.** Confirm with native Grep when every occurrence
  matters; read the target file natively before editing.
- **Errors on empty content match.** `--content config` (or MCP
  `content="config"`) in a repo with no matching files fails with
  `No supported files found under <path>` (CLI exits 1 with `ValueError`; MCP
  returns an error string), not empty results. Pick a content type the repo
  actually has (check `semble file-types`).
