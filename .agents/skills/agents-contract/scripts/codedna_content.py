"""codedna_content.py — Report comment lines outside the permitted CodeDNA content set.

exports: check_comment_content | check_examples
used_by: .agents/skills/agents-contract/scripts/codedna_check.py → check_comment_content and check_examples [cascade]
rules:   Permitted content is fixed: a declaration summary, L1 field lines, Rules:/message: lines and their continuations; the scan is line- and span-based and errs toward reporting — a false positive means the comment belongs under Rules:/message:. Data lines (heredoc bodies) are never comments, and a first-line `#!` is a shebang in every dialect.
agent:   grok-4.6 | xai | 2026-10-31 | unknown | comments now come from profile-derived spans only, so a marker at the start of a multi-line string line is code; doc markers and reconstructed directives are exempt
agent:   fx | unknown | 2026-11-05 | unknown | split Python content scanning out of check_comment_content
agent:   unknown | nexrouter | 2026-11-21 | unknown | exposed _comment_bodies and _is_directive_body to comment_budget.py and declared the consumer
agent:   gemini-4-neon | google | 2026-11-26 | d7bcc136-70e7-4923-8114-ec7f030fb78d | removed deleted comment_budget.py from used_by
agent:   gemini-4-neon | google | 2026-12-03 | e07d18d7-58fe-4186-873e-72e887bf7cb8 | dropped stale PowerShell gap, excluded L1 filename from 15-word summary cap, and checked TODO markers before summary-cap reporting
message: The scan is line- and span-based: a permitted summary line needs a declaration below it, and when unsure it reports. Known gaps: heredoc bodies outside shell (Ruby, Perl, PHP) can read as comments; an unterminated shell heredoc body reports as prose, because a missing terminator must never silence the rest of the file. In contract examples, repeat a field label on every docstring line after the summary.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import NamedTuple

from codedna_headers import _header_entries
from codedna_masking import _python_scan_inputs, _shell_heredoc_lines, mask_code
from codedna_spec import (
    EM_DASH,
    L1_FIELDS,
    L2_FIELDS,
    SUMMARY_WORD_LIMIT,
    LanguageProfile,
    profile_for,
    _CODEISH_LINE,
    _COMMENT_LABEL,
    _DOC_LABEL,
    _FIELD_LINE,
    _GROUP_DECL,
    _L2_LABEL_LINE,
    _PY_DOCSTRING,
    _PY_FENCE,
    _TODO_MARKER,
    _TYPE_DECL,
)


class _ScanContext(NamedTuple):
    profile: LanguageProfile
    masked: list[str]
    originals: list[str]
    skip_lines: frozenset[int]
    comment_lines: frozenset[int] | None
    header_zone: int
    comment_bodies: dict[int, tuple[str, ...]]


class _ScanState(NamedTuple):
    depth: int
    type_body_depth: int
    paren_group_depth: int
    paren_depth: int
    prev_label: str | None


_START_STATE = _ScanState(0, 0, 0, 0, None)
_PY_PROFILE = profile_for(Path("sample.py"))


def _word_count(line: str) -> int:
    """Count tokens carrying an alphanumeric character.

    Rules:   Punctuation-only tokens such as an em dash are not words.
    """
    return sum(1 for token in line.split() if any(ch.isalnum() for ch in token))


def _docstring_findings(docstring: str, allowed_fields, where: str) -> list[str]:
    """Lint one Python docstring against the permitted content set.

    Rules:   The first line may be a summary; every later line repeats a label; wrapped continuations report on purpose.
    """
    findings: list[str] = []
    lines = [line for line in docstring.splitlines() if line.strip()]
    if not lines:
        return findings
    summary = lines[0].strip()
    summary_text = (
        summary.split(EM_DASH, 1)[1].strip()
        if allowed_fields == L1_FIELDS and EM_DASH in summary
        else summary
    )
    summary_words = _word_count(summary_text)
    if summary_words > SUMMARY_WORD_LIMIT:
        findings.append(
            f"{where}: summary line holds {summary_words} words; cap is {SUMMARY_WORD_LIMIT}: {summary[:60]}"
        )
    for line in lines[1:]:
        match = _DOC_LABEL.match(line)
        if match:
            if match.group(1).lower() in allowed_fields:
                continue
            findings.append(f"{where}: field `{match.group(1)}:` is not permitted here")
            continue
        findings.append(f"{where}: line is outside the permitted content: {line.strip()[:60]}")
    return findings


def _parse_python(text: str) -> ast.Module | None:
    """Return the parsed module, or None when the source does not parse.

    Rules:   ValueError covers the null-byte refusal ast.parse raises on binary content — that must not abort the run.
    """
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError):
        return None


def _python_content_findings(path: Path, text: str) -> list[str]:
    """Scan one Python module's docstrings and `#` comments.

    Rules:   A module that does not parse still gets its `#` comments; one that does not tokenize keeps the docstring findings already collected; line numbers address the comment's own line.
    """
    findings: list[str] = []
    module_doc = _PY_DOCSTRING.match(text)
    if module_doc:
        findings.extend(_docstring_findings(module_doc.group(2), L1_FIELDS, f"{path.name} module"))
    tree = _parse_python(text)
    if tree is not None:
        for node in ast.walk(tree):
            if not isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            docstring = ast.get_docstring(node, clean=False)
            if docstring is None:
                continue
            findings.extend(
                _docstring_findings(docstring, L2_FIELDS, f"{path.name} [{getattr(node, 'name', '')}]")
            )
    scan_inputs = _python_scan_inputs(text)
    if scan_inputs is None:
        return findings
    masked_text, comment_lines, comment_bodies = scan_inputs
    findings.extend(
        _scan_content(
            profile_for(path),
            masked_text.split("\n"),
            text.split("\n"),
            comment_lines=comment_lines,
            comment_bodies=comment_bodies,
        )
    )
    return findings


def check_comment_content(path: Path) -> list[str]:
    """Return findings for comment lines outside the permitted CodeDNA content.

    Rules:   Permitted: declaration summaries, L1 field lines, Rules:/message: lines and continuations; exemptions: tool directives, the shell shebang, rust doc, SPDX license lines, and shell heredoc bodies; line numbers address the comment's own line; a Python file that does not parse still gets its `#` comments scanned, and a Python file that does not tokenize gets its docstrings checked only.
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return [f"unreadable: {error}"]
    if "\x00" in text:
        return []
    profile = profile_for(path)
    if path.suffix.lower() == ".py":
        return _python_content_findings(path, text)
    spans: list[tuple[int, int]] = []
    masked = mask_code(profile, text, spans)
    skip_lines = _shell_heredoc_lines(text) if profile.name == "shell" else frozenset()
    return _scan_content(
        profile,
        masked.splitlines(),
        text.splitlines(),
        skip_lines,
        comment_bodies=_comment_bodies(profile, text, spans),
    )


def _comment_bodies(
    profile: LanguageProfile, text: str, spans: list[tuple[int, int]]
) -> dict[int, tuple[str, ...]]:
    """Map comment spans to stripped bodies by line number.

    Rules:   A span may cover a trailing comment or several block-comment lines; strip the profile's opening and closing markers and one block-decoration star so the content classifier sees prose only. Empty bodies are dropped; empty `Rules:` continuations add nothing.
    """
    lines = text.split("\n")
    starts: list[int] = []
    position = 0
    for line in lines:
        starts.append(position)
        position += len(line) + 1
    bodies: dict[int, list[str]] = {}
    for start, end in spans:
        for line_number, line_start in enumerate(starts):
            line = lines[line_number]
            line_end = line_start + len(line)
            if line_end < start or line_start >= end:
                continue
            left = max(start - line_start, 0)
            right = min(end - line_start, len(line))
            body = _comment_fragment_body(profile, line[left:right])
            if body:
                bodies.setdefault(line_number + 1, []).append(body)
    return {line: tuple(items) for line, items in bodies.items()}


def _comment_fragment_body(profile: LanguageProfile, fragment: str) -> str:
    """Strip comment delimiters and block decoration from one fragment.

    Rules:   Profile markers are removed longest-first and word markers case-insensitively; a Lua long bracket loses its `[[`/`]]` shell; one leading `*` remains block decoration only when the fragment did not open with a line-comment marker.
    """
    body = fragment.strip()
    opened = False
    for marker in profile.strip_prefixes:
        if marker and body.startswith(marker):
            body = body[len(marker):]
            opened = marker in {item.open for item in profile.block_markers}
            break
    lowered = body.lower()
    for word in profile.word_markers:
        if lowered.startswith(word):
            body = body[len(word):]
            break
    closes = [marker.close for marker in profile.block_markers]
    stripped = body.rstrip()
    for closer in sorted(closes, key=len, reverse=True):
        if stripped.endswith(closer):
            stripped = stripped[: -len(closer)]
            break
    body = re.sub(r"^\[=*\[|\]=*\]$", "", stripped).strip()
    if not opened and body.startswith("*") and not body.startswith("*/"):
        body = body[1:].lstrip()
    return body.strip()


def _scan_content(
    profile: LanguageProfile,
    masked: list[str],
    originals: list[str],
    skip_lines: frozenset[int] = frozenset(),
    comment_lines: frozenset[int] | None = None,
    comment_bodies: dict[int, tuple[str, ...]] | None = None,
) -> list[str]:
    """Report comment lines outside the permitted CodeDNA content set.

    Rules:   Permitted: L1 field lines with continuations, one summary line per declaration (top-level, grouped, or struct member), Rules:/message: lines with continuations, tool directives, rust doc, the shell shebang. Context comes from masked code: brace depth for type bodies, paren depth for groups, declarations for summaries. `skip_lines` holds data lines (shell heredoc bodies) that are never comments; `comment_lines` replaces the prefix test with exact positions when the caller knows them (Python); `comment_bodies` carries trailing and multiline bodies that a line-prefix test cannot see.
    """
    context = _ScanContext(
        profile,
        masked,
        originals,
        skip_lines,
        comment_lines,
        _header_line_count(profile, originals),
        comment_bodies or {},
    )
    state = _START_STATE
    findings: list[str] = []
    for index, raw in enumerate(originals):
        line_findings, state = _scan_line(context, state, index, raw)
        findings.extend(line_findings)
    return findings


def _scan_line(
    context: _ScanContext, state: _ScanState, index: int, raw: str
) -> tuple[list[str], _ScanState]:
    """Route one line: data, code context, or comment inspection.

    Rules:   Order matters — skip lines, blanks, block bodies, and directives settle before comment classification; only a code line advances the depth counters.
    """
    line_no = index + 1
    stripped = raw.strip()
    if line_no in context.skip_lines or not stripped:
        return [], state._replace(prev_label=None)
    bodies = context.comment_bodies.get(line_no)
    if bodies:
        if line_no <= context.header_zone:
            return [], state
        if context.masked[index].strip():
            state = _advance_code_state(context, state, index)
        findings: list[str] = []
        for body in bodies:
            line_findings, state = _comment_body(context, state, index, body)
            findings.extend(line_findings)
        return findings, state
    if context.profile.is_directive(stripped) or stripped.startswith("#!"):
        return [], state._replace(prev_label=None)
    if any(stripped.startswith(marker) for marker in context.profile.doc_markers):
        return [], state
    if context.comment_lines is not None and line_no in context.comment_lines:
        return [], state
    return [], _advance_code_state(context, state, index)


def _advance_code_state(context: _ScanContext, state: _ScanState, index: int) -> _ScanState:
    """Update the depth counters after one code line.

    Rules:   The masked line drives the counters; a code line always closes the label window.
    """
    depth, type_body_depth, paren_group_depth, paren_depth = _code_depths(
        state, context.masked[index].strip()
    )
    return state._replace(
        depth=depth,
        type_body_depth=type_body_depth,
        paren_group_depth=paren_group_depth,
        paren_depth=paren_depth,
        prev_label=None,
    )


def _code_depths(state: _ScanState, masked_code: str) -> tuple[int, int, int, int]:
    """Return the new depth counters for one code line.

    Rules:   The type-body reset precedes brace counting; a struct/interface body opens one level down and closes when the depth falls back; a value group tracks parens until they balance.
    """
    depth = state.depth
    type_body_depth = state.type_body_depth
    if type_body_depth and depth < type_body_depth:
        type_body_depth = 0
    opens = masked_code.count("{")
    closes = masked_code.count("}")
    if not type_body_depth and _TYPE_DECL.match(masked_code) and opens > closes:
        type_body_depth = depth + 1
    paren_group_depth = state.paren_group_depth
    paren_depth = state.paren_depth
    if not paren_group_depth and masked_code.endswith("("):
        paren_group_depth = depth + 1
    depth += opens - closes
    paren_depth += masked_code.count("(") - masked_code.count(")")
    if paren_group_depth and paren_depth <= 0:
        paren_group_depth = 0
        paren_depth = 0
    return depth, type_body_depth, paren_group_depth, paren_depth


def _comment_body(
    context: _ScanContext, state: _ScanState, index: int, body: str
) -> tuple[list[str], _ScanState]:
    """Inspect one comment body already stripped of its delimiters.

    Rules:   Tool directives are exempt before prose classification; a `#!` on line 1 is the shebang of an executable Python file; label lines open a continuation window; continuations and L1 fields are permitted; everything else classifies by content; the window closes when a finding lands.
    """
    inner = body.strip()
    if not inner:
        return [], state
    if index == 0 and inner.startswith("!"):
        return [], state
    if _is_directive_body(context.profile, inner):
        return [], state
    if _L2_LABEL_LINE.match(inner):
        return [], state._replace(prev_label=inner)
    if state.prev_label is not None:
        return [], state._replace(prev_label=inner)
    if _FIELD_LINE.match(inner):
        return [], state
    return _classify_content(context, state, index, inner), state._replace(prev_label=None)


def _is_directive_body(profile: LanguageProfile, body: str) -> bool:
    """Judge a delimiter-stripped comment body a tool directive or doc marker.

    Rules:   Reconstruct the marker in both spaced and unspaced forms because `//go:` and `// eslint` differ; a doc marker (`///`, `//!`) is exempt once reconstructed; an SPDX body is exempt anywhere.
    """
    if profile.is_directive(body) or (profile.shebang and body.startswith("!")):
        return True
    candidates = [body]
    for prefix in profile.strip_prefixes:
        candidates.extend((prefix + body, prefix + " " + body))
    if any(candidate.startswith(marker) for candidate in candidates for marker in profile.doc_markers):
        return True
    return any(profile.is_directive(candidate) for candidate in candidates)


def _classify_content(
    context: _ScanContext, state: _ScanState, index: int, inner: str
) -> list[str]:
    """Classify one comment body into its findings.

    Rules:   A summary line needs the declaration probe below it; TODO markers and code-shaped bodies report their own messages.
    """
    if _TODO_MARKER.search(inner):
        return [
            f"{index + 1}: mid-stream TODO marker outside Rules:/message: — port it to a Rules block or delete: {inner[:60]}"
        ]
    masked_code = context.masked[index].strip()
    if _summary_permitted(
        context.profile,
        context.masked,
        index,
        masked_code,
        state.type_body_depth,
        state.depth,
        state.paren_group_depth,
        state.paren_depth,
    ):
        if _word_count(inner) <= SUMMARY_WORD_LIMIT:
            return []
        return [
            f"{index + 1}: summary line holds {_word_count(inner)} words; cap is {SUMMARY_WORD_LIMIT}: {inner[:60]}"
        ]
    if _CODEISH_LINE.search(inner):
        return [f"{index + 1}: commented-out code is outside the permitted content: {inner[:60]}"]
    return [
        f"{index + 1}: comment is outside the permitted content (publish as Rules:/message: or delete): {inner[:60]}"
    ]


def _header_line_count(profile: LanguageProfile, originals: list[str]) -> int:
    """Return the leading header's last line number for exemption.

    Rules:   Python has no header zone — the docstring carries the L1 fields and tokenized comment_lines already classify its `#` lines separately, so no docstring-adjacent `#` line rides the exemption; other languages exempt their leading comment block.
    """
    entries = _header_entries(profile, originals)
    if profile.name == "python":
        return 0
    return entries[-1][0] if entries else 0


def _summary_permitted(
    profile: LanguageProfile,
    masked: list[str],
    index: int,
    masked_code: str,
    type_body_depth: int,
    depth: int,
    paren_group_depth: int = 0,
    paren_depth: int = 0,
) -> bool:
    """Decide whether one comment line documents the declaration below it.

    Rules:   The next non-blank masked line must start a declaration, or sit inside a struct body or an open value group; a statement never qualifies; the probe skips comment-masked blank rows within 60 lines.
    """
    if _CODEISH_LINE.search(masked_code):
        return False
    hops = 0
    for follow in range(index + 1, min(index + 60, len(masked))):
        nxt = masked[follow].strip()
        if not nxt:
            continue
        if _GROUP_DECL.match(nxt) or _TYPE_DECL.match(nxt):
            return True
        if type_body_depth and depth == type_body_depth:
            return True
        if paren_group_depth and depth == paren_group_depth:
            return True
        if paren_depth > 0:
            return True
        hops += 1
        if hops >= 8:
            return False
    return False


def _example_block_findings(block: str, where: str) -> list[str]:
    """Lint one fenced example.

    Rules:   Comments must be CodeDNA content; a block that does not parse as Python reports the parse error.
    """
    findings = [
        f"{where}: comment is outside the permitted content: {line.strip()[:60]}"
        for line in block.splitlines()
        if line.strip().startswith("#")
        and not _COMMENT_LABEL.match(line.strip())
        and not _PY_PROFILE.is_directive(line.strip())
        and not line.strip().startswith("#!")
    ]
    try:
        tree = ast.parse(block)
    except SyntaxError as error:
        findings.append(f"{where}: block does not parse as Python (line {error.lineno})")
        return findings
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        docstring = ast.get_docstring(node, clean=False)
        if docstring is None:
            continue
        allowed = L1_FIELDS if isinstance(node, ast.Module) else L2_FIELDS
        findings.extend(
            _docstring_findings(docstring, allowed, f"{where} [{getattr(node, 'name', 'module')}]")
        )
    return findings


def check_examples(text: str, source: str = "AGENTS.md") -> list[str]:
    """Return the findings for the Python examples inside a contract document.

    Rules:   Lint every fenced python block — examples are the artifact agents copy, so they obey the same content rules this document states.
    """
    findings: list[str] = []
    for index, block in enumerate(_PY_FENCE.findall(text), start=1):
        findings.extend(_example_block_findings(block, f"{source} example {index}"))
    return findings
