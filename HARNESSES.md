# Supported Harnesses

`lowheat` targets the Tier-1 harnesses actively tested and used daily, plus the shared `~/.agents/skills/` Agent Skills standard surface.

| Harness | User Config Root | Memory Files (User / Project) | Companions | Skills (User / Project) | Subagent Format |
|---|---|---|---|---|---|
| `claude` | `~/.claude` | `CLAUDE.md` / `AGENTS.md`, `CLAUDE.md` | Sibling | `~/.claude/skills` / `.claude/skills`, `.agents/skills` | Markdown (`tools` + `disallowedTools`) |
| `codex` | `~/.codex` | `AGENTS.md` / `AGENTS.md` | Sibling | `~/.agents/skills` / `.agents/skills` | TOML (`name`, `description`, `sandbox_mode`, `developer_instructions`) |
| `opencode` | `~/.config/opencode` | `AGENTS.md` / `AGENTS.md` | Sibling | `~/.agents/skills` / `.agents/skills` | Markdown (`mode: subagent`, `permissions:` array on read-only, no `name:`) |
| `commandcode` | `~/.commandcode` | `AGENTS.md` / `AGENTS.md` | Sibling | `~/.agents/skills` / `.agents/skills` | Markdown (snake_case `tools` + `disallowedTools`) |
| `grok` | `~/.grok` | `AGENTS.md` / `AGENTS.md` | `rules/` / `.grok/rules/` | `~/.agents/skills` / `.agents/skills` | Markdown (`readonly: true`, Grok tools + `disallowedTools`) |
| `fx` | `~/.fx` | `AGENTS.md` / `AGENTS.md` | Sibling (copied) | `~/.fx/skills` (copied) / `.agents/skills` | Profile dir (`agents/<name>/profile.json` + `prompt.md`) |
| `agy` | `~/.gemini/config` | `AGENTS.md`, `GEMINI.md` / `AGENTS.md` only | Sibling | `~/.gemini/config/skills` / `.agents/skills` | None |
| `agents` | `~/.agents` | — | — | `~/.agents/skills` / `.agents/skills` | None |

## Verified Harness Quirks (Dec 2026 Docs)

- **Read-only is not a sandbox:** `reviewer` and `auditor` agents deny edit tools where the harness supports it, but keep shell access for `git diff`/`git log`; a shell command can still write. Codex `sandbox_mode` is advisory when the parent session is writable.
- **Shared skills dedup:** `codex`, `opencode`, `commandcode`, and `grok` all discover `~/.agents/skills/`, so `install.py` links skills there once instead of creating duplicate entries in per-harness skill folders.
- **`commandcode`:** Uses lowercase snake_case tool names (`read_file`, `read_directory`, `grep`, `glob`, `shell_command`, `edit_file`, `write_file`) in agent frontmatter—not Claude Code's capitalized tool IDs.
- **`fx`:** Skips skill symlinks pointing outside its discovery roots and rejects repo profile symlinks pointing outside the workspace; `install.py` writes regular copies for `fx`, ignores `__pycache__`/`.pyc`, sets `"mcp_servers": []` on read-only profiles (`reviewer`, `auditor`), and enables `"skill"` on `builder`.
- **`codex`:** Subagents inherit the parent session's live sandbox and approval controls; `sandbox_mode` is included as a default, not a hard override over a writable parent turn.
- **`opencode`:** Targets OpenCode 2 (`agents/*.md`, `mode: subagent`, only recognized keys — no `name:`). Read-only subagents set `permissions:` to deny `edit` and `subagent` without wildcard `allow` rules, so user global `shell` / `.env` safety rules are never overridden. `builder` inherits user global permissions directly.
- **`grok`:** Terminal UI eagerly loads every `*.md` in `.grok/rules/` in full, so the two companions are a resident per-session cost (`AGENTS.md` is budgeted separately at <= 6,000 B); read-only agents need explicit Grok tool IDs plus `disallowedTools`.
- **`agy`:** Enforces a 24,000 B per-file cap; project scope omits `GEMINI.md` to avoid double-loading. Core `AGENTS.md` stays <= 6,000 B.
