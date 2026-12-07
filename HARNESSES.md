# Supported Harnesses

`lowheat` targets the Tier-1 harnesses actively tested and used daily, plus the central `~/.agents/skills/` standard surface.

| Harness | User Config Root | Memory Files (User / Project) | Companions | Skills | Subagent Format |
|---|---|---|---|---|---|
| `claude` | `~/.claude` | `AGENTS.md`, `CLAUDE.md` / same | Sibling | `~/.claude/skills` | Markdown frontmatter (Claude tool IDs) |
| `codex` | `~/.codex` | `AGENTS.md` / `AGENTS.md` | Sibling | `~/.codex/skills` | TOML (`sandbox_mode = "read-only"` / `"workspace-write"`) |
| `opencode` | `~/.config/opencode` | `AGENTS.md` / `AGENTS.md` | Sibling | `~/.agents/skills` | Markdown frontmatter (`mode: subagent` + `permission`) |
| `commandcode` | `~/.commandcode` | `AGENTS.md` / `AGENTS.md` | Sibling | `~/.commandcode/skills` | Markdown frontmatter (Claude-compatible tool IDs) |
| `grok` | `~/.grok` | `AGENTS.md` / `AGENTS.md` | `rules/` / `.grok/rules/` | `~/.grok/skills` | Markdown frontmatter (`readonly: true`, Grok tools + `disallowedTools`) |
| `fx` | `~/.fx` | `AGENTS.md` / `AGENTS.md` | Sibling (copied) | `~/.fx/skills` (copied) | None |
| `agy` | `~/.gemini/config` | `AGENTS.md`, `GEMINI.md` / `AGENTS.md` only | Sibling | `~/.gemini/config/skills` | None |
| `agents` | `~/.agents` | — | — | `~/.agents/skills` | None |

## Verified Harness Quirks

- **`fx`:** Rejects symlinked instructions and skill directories; `install.py` writes regular file/directory copies and ignores `__pycache__`/`.pyc` during checks.
- **`agy`:** Enforces a 24,000 B per-file cap; project scope omits `GEMINI.md` to avoid loading the contract twice. Core `AGENTS.md` stays <= 6,000 B for ample headroom.
- **`grok`:** Scans `rules/` rather than expanding `@` imports, and its agent tool allowlist fails open on unknown tool IDs—read-only renders explicitly set Grok tool names plus `disallowedTools`.
- **Read-only enforcement:** Only `codex` (`sandbox_mode = "read-only"`) enforces OS-level read-only sandboxing on shell commands; all other harnesses rely on tool restrictions and reviewer discipline.
