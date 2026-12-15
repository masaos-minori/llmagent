#!/usr/bin/env python3
"""_docs_consistency_lib.py — Shared scaffolding for per-domain docs consistency checkers.

Extracted from tools/check_agent_docs_consistency.py so that
tools/check_mcp_docs_consistency.py (and any future per-domain checker) can
reuse the same Issue shape and CLI reporting instead of re-implementing them.
`DocFile` and `discover_md_files` live in tools/_docs_markdown.py.

Not a check script itself — has no __main__ entry point.
"""

from __future__ import annotations

import posixpath
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from tools._docs_content_policy_helpers import _is_guard_end, _is_guard_start
from tools._docs_markdown import DocFile

# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Issue:
    """A single consistency issue found."""

    file: str  # relative path within docs/
    line_no: int
    severity: str  # "ERROR" or "WARNING"
    message: str


# ---------------------------------------------------------------------------
# Generic checks shared across domains: broken internal links and
# removed-legacy-doc-file references. Both operate over the full docs/
# directory listing (not just the caller's prefix-filtered files) so a link
# from an agent doc to a removed RAG doc is still caught.
# ---------------------------------------------------------------------------

_MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
_DOCS_BASENAME_RE = re.compile(r"`((?:[a-z][a-z0-9]*_)?[0-9]{2}_[a-z0-9_-]+\.md)`")
_HISTORICAL_MARKERS: frozenset[str] = frozenset(
    {
        "legacy",
        "historical",
        "archive only",
        "was:",
        "removed",
        "retired",
        "deprecated",
        "no separate",
        "削除済み",
        "旧",
    }
)
_SENTENCE_END_RE = re.compile(r"[.!?:;。；：！？]+")

# The narrowed history-marker vocabulary shared with tools/check_docs_quality.py
# (adrval001): its stale-mention exemption must keep exactly these six members,
# while `_HISTORICAL_MARKERS` above stays the wider set feeding `is_historical_line`.
QUALITY_HISTORICAL_MARKERS: frozenset[str] = frozenset(
    {"legacy", "historical", "archive only", "resolved", "was:", "removed"}
)


def _split_link_target(target: str) -> tuple[str, str | None]:
    """Split a link target into (file_part, anchor_part_or_None)."""
    if "#" in target:
        file_part, _, anchor = target.partition("#")
        return file_part, anchor
    return target, None


def is_historical_line(line: str) -> bool:
    """True if *line* explicitly marks its content as historical/removed context."""
    lowered = line.lower()
    return any(marker.lower() in lowered for marker in _HISTORICAL_MARKERS)


def _blank_backticked_spans(line: str) -> str:
    """Return *line* with every character between a pair of backticks blanked.

    Terminators inside inline code -- the dots of a quoted filename -- must not
    create a sentence boundary, so they are hidden from the boundary scan. A line
    with an unbalanced backtick blanks to the line end, which can only widen the
    sentence the exemption test reads.
    """
    chars = list(line)
    inside = False
    for index, char in enumerate(chars):
        if char == "`":
            inside = not inside
        elif inside:
            chars[index] = " "
    return "".join(chars)


def is_historical_mention(line: str, start: int, end: int) -> bool:
    """True if the sentence containing ``line[start:end]`` marks it as historical.

    Sentence boundaries are the terminator runs of the blanked copy of *line*,
    considered only where they fall outside ``start:end``, so a quoted name never
    splits its own sentence. The terminator itself stays inside the sentence: the
    `was:` marker ends with one.
    """
    blanked = _blank_backticked_spans(line)
    begin = 0
    stop = len(line)
    for match in _SENTENCE_END_RE.finditer(blanked):
        if match.end() <= start:
            begin = match.end()
        elif match.start() >= end:
            stop = match.end()
            break
    lowered = line[begin:stop].lower()
    return any(marker.lower() in lowered for marker in _HISTORICAL_MARKERS)


_APPROVED_RECORD_HEADINGS: frozenset[str] = frozenset(
    {"## Approval", "## Known Deviations"}
)
_ADR_DOCS_PREFIX = "10_adr/"


def _marker_before_match(stripped: str, offset: int) -> bool:
    """True if a `QUALITY_HISTORICAL_MARKERS` marker occurs in the same sentence
    as, and strictly before, *offset* in the stripped line.

    Sentence boundaries are the terminator runs of the blanked copy of the line,
    the same scan `is_historical_mention` uses; only the text between the span
    start and *offset* is tested, so a marker after the match never exempts it.
    """
    blanked = _blank_backticked_spans(stripped)
    begin = 0
    for match in _SENTENCE_END_RE.finditer(blanked):
        if match.end() <= offset:
            begin = match.end()
        else:
            break
    lowered = stripped[begin:offset].lower()
    return any(marker in lowered for marker in QUALITY_HISTORICAL_MARKERS)


def _heading_governing(lines: list[str], line_no: int) -> str | None:
    """The stripped text of the last `## ` heading above line *line_no*, if any."""
    current: str | None = None
    for line in lines[: line_no - 1]:
        stripped = line.strip()
        if stripped.startswith("## "):
            current = stripped
    return current


def _in_auto_generated_block(lines: list[str], line_no: int) -> bool:
    """True if line *line_no* (1-based) lies inside an auto-generated guarded block."""
    in_block = False
    for line in lines[:line_no]:
        if _is_guard_start(line):
            in_block = True
        elif _is_guard_end(line):
            in_block = False
    return in_block


def is_stale_mention_exempt(
    lines: list[str], line_no: int, match_offset: int, rel_path: str
) -> bool:
    """True if the stale-pattern match exempts the line from a default-exempt rule.

    *match_offset* is the regex match start within the stripped text of line
    *line_no* (1-based), as the per-line rule match in `tools/check_docs_quality.py`
    reports it. A line is exempt only when it is a Markdown table row (a
    rename-mapping row documents the rename), a `QUALITY_HISTORICAL_MARKERS`
    marker precedes the match in the same sentence, the line lies inside a
    `## Approval` or `## Known Deviations` section of a `docs/10_adr/` document
    (an approved deviation record), or it lies inside an auto-generated guarded
    block. An incidental marker after the match, or in an earlier sentence,
    does not exempt (adrval001 REQ-004).
    """
    stripped = lines[line_no - 1].strip()
    if stripped.startswith("|"):
        return True
    if _marker_before_match(stripped, match_offset):
        return True
    if rel_path.startswith(_ADR_DOCS_PREFIX):
        if _heading_governing(lines, line_no) in _APPROVED_RECORD_HEADINGS:
            return True
    return _in_auto_generated_block(lines, line_no)


_FENCE_RE = re.compile(r"^\s*```")
_ATX_HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
_LINK_TEXT_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_NON_SLUG_CHAR_RE = re.compile(r"[^\w\- ]")


def _slugify_heading(text: str) -> str:
    """GitHub-style heading slug: lowercase, punctuation stripped, spaces to hyphens."""
    plain = _LINK_TEXT_RE.sub(r"\1", text).strip().lower()
    return _NON_SLUG_CHAR_RE.sub("", plain).replace(" ", "-")


def _heading_slugs(lines: list[str]) -> set[str]:
    """Return the anchor slugs of the headings in *lines*.

    Headings inside fenced code blocks are ignored; the n-th repeat of an
    identical slug gets the suffix ``-n`` (``-1``, ``-2``, ...).
    """
    slugs: set[str] = set()
    seen: dict[str, int] = {}
    in_fence = False
    for line in lines:
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = _ATX_HEADING_RE.match(line)
        if match is None:
            continue
        base = _slugify_heading(match.group(1))
        count = seen.get(base, 0)
        seen[base] = count + 1
        slugs.add(base if count == 0 else f"{base}-{count}")
    return slugs


def _anchor_issue(doc: DocFile, line_no: int, anchor: str, target_name: str) -> Issue:
    return Issue(
        file=doc.rel_path,
        line_no=line_no,
        severity="WARNING",
        message=f"anchor '#{anchor}' not found in headings of {target_name}",
    )


def check_broken_internal_links(docs_dir: Path, files: list[DocFile]) -> list[Issue]:
    """Flag [text](path.md) / [text](path.md#anchor) links that don't resolve.

    A missing target file is an ERROR. An ``#anchor`` (same-page links included)
    that matches no heading of the target document is a WARNING.

    A file part carrying a ``/`` resolves against the linking document's own
    directory (adrval001); a resolved path leaving the docs root stays out of
    scope. A bare file part resolves document-relative first and falls back to
    a unique basename match. Documents sharing one basename yield one collision
    ERROR, and a bare link onto an ambiguous basename is covered by that
    finding instead of the fallback.
    """
    issues: list[Issue] = []
    docs_rels = sorted(
        path.relative_to(docs_dir).as_posix() for path in docs_dir.rglob("*.md")
    )
    docs_by_rel = {rel: docs_dir / rel for rel in docs_rels}
    basenames: dict[str, list[str]] = {}
    for rel in docs_rels:
        basenames.setdefault(rel.rsplit("/", 1)[-1], []).append(rel)
    for name, rels in sorted(basenames.items()):
        if len(rels) > 1:
            issues.append(
                Issue(
                    file=rels[0],
                    line_no=1,
                    severity="ERROR",
                    message=(
                        f"duplicate doc basename {name!r} collides across "
                        f"{', '.join(rels)}"
                    ),
                )
            )
    slug_cache: dict[str, set[str] | None] = {}

    def target_slugs(rel: str) -> set[str] | None:
        if rel not in slug_cache:
            try:
                text = docs_by_rel[rel].read_text(encoding="utf-8")
            except OSError:
                slug_cache[rel] = None
            else:
                slug_cache[rel] = _heading_slugs(text.splitlines())
        return slug_cache[rel]

    for doc in files:
        own_slugs: set[str] | None = None
        try:
            doc_rel = doc.path.relative_to(docs_dir).as_posix()
        except ValueError:
            doc_rel = doc.rel_path  # synthetic fixtures name the tree-relative path
        doc_dirname = posixpath.dirname(doc_rel)
        for line_no, line in enumerate(doc.lines, start=1):
            for match in _MD_LINK_RE.finditer(line):
                target = match.group(1).strip()
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                file_part, anchor = _split_link_target(target)
                if not file_part:
                    if anchor:  # same-page "#anchor" link
                        if own_slugs is None:
                            own_slugs = _heading_slugs(doc.lines)
                        if anchor not in own_slugs:
                            issues.append(
                                _anchor_issue(doc, line_no, anchor, doc.rel_path)
                            )
                    continue
                resolved = posixpath.normpath(posixpath.join(doc_dirname, file_part))
                if resolved.startswith("..") or resolved.startswith("/"):
                    continue  # relative paths outside docs/ are out of scope
                if "/" in file_part:
                    target_name = resolved
                    target_rel = resolved if resolved in docs_by_rel else None
                else:
                    target_name = file_part
                    if resolved in docs_by_rel:
                        target_rel = resolved
                    elif basenames.get(file_part, []) == []:
                        target_rel = None
                    elif len(basenames[file_part]) > 1:
                        continue  # ambiguous: the collision finding covers it
                    else:
                        target_rel = basenames[file_part][0]
                if target_rel is None:
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=line_no,
                            severity="ERROR",
                            message=(
                                f"broken internal link target {target_name!r} "
                                f"(referenced doc file does not exist under docs/)"
                            ),
                        )
                    )
                elif anchor:
                    slugs = target_slugs(target_rel)
                    if slugs is not None and anchor not in slugs:
                        issues.append(_anchor_issue(doc, line_no, anchor, target_name))
    return issues


def check_removed_file_references(docs_dir: Path, files: list[DocFile]) -> list[Issue]:
    """Flag inline-code-quoted doc-basename mentions of files that don't exist.

    A mention is skipped only when the sentence that contains it marks it as
    historical -- this doc set's established convention for intentionally naming
    a removed file as migration context. The exemption is per mention, not per
    line, so a line that names one retired page and one unmarked page still
    reports the second.
    """
    issues: list[Issue] = []
    existing_files = {f.name for f in docs_dir.rglob("*.md")}

    for doc in files:
        for line_no, line in enumerate(doc.lines, start=1):
            for match in _DOCS_BASENAME_RE.finditer(line):
                filename = match.group(1)
                if filename in existing_files:
                    continue
                if is_historical_mention(line, match.start(), match.end()):
                    continue
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=line_no,
                        severity="ERROR",
                        message=(
                            f"reference to removed/nonexistent doc file `{filename}`"
                        ),
                    )
                )
    return issues


# ---------------------------------------------------------------------------
# Directory-listing completeness — a doc that hand-enumerates a directory's
# entries (a file tree, an ownership table, ...) drifts whenever an entry is
# added on disk without updating the doc. Callers do their own doc-specific
# extraction (table rows, ASCII tree branches, ...) and pass the resulting
# name set here; this only does the "compare against disk" half so the
# comparison logic isn't reimplemented per caller.
# ---------------------------------------------------------------------------


def check_directory_listing_completeness(
    rel_doc_path: str,
    line_no: int,
    listed_names: frozenset[str],
    actual_dir: Path,
    *,
    label: str | None = None,
) -> list[Issue]:
    """Flag directory entries that exist on disk but are absent from *listed_names*.

    Best-effort: returns [] if *actual_dir* does not exist rather than raising,
    since a doc describing a since-removed directory is a different kind of
    drift (covered by check_removed_file_references-style checks).
    """
    if not actual_dir.is_dir():
        return []
    actual_names = {p.name for p in actual_dir.iterdir()}
    missing = sorted(actual_names - listed_names)
    if not missing:
        return []
    where = label or str(actual_dir)
    return [
        Issue(
            file=rel_doc_path,
            line_no=line_no,
            severity="WARNING",
            message=(
                f"directory listing for {where} omits entries present on "
                f"disk: {missing}"
            ),
        )
    ]


# ---------------------------------------------------------------------------
# Slash-command drift vs command_defs_list.py's _COMMANDS — shared because
# both Agent and MCP docs cite REPL slash commands.
# ---------------------------------------------------------------------------

_COMMAND_DEF_RE = re.compile(r'CommandDef\(\s*(?:name\s*=\s*)?"(/[a-z][a-z0-9_]*)"')
_DOC_SLASH_COMMAND_RE = re.compile(
    r"(?<![`/a-zA-Z0-9>])/(mcp|db|debug|audit|memory|mdq|rag|help|config|"
    r"stats|set|reload|context|compact|system|session|clear|undo|history|"
    r"export|plan|approve|reject|skill)(?:[- ][a-z][a-z0-9_-]*)?\b"
)


def extract_registered_command_names(repo_root: Path) -> frozenset[str] | None:
    """Regex-extract slash command names from command_defs_list.py's CommandDef(...) calls.

    Returns None if the source file cannot be found (best-effort; the caller
    should skip the check rather than fail noisily).
    """
    src = repo_root / "scripts" / "agent" / "commands" / "command_defs_list.py"
    if not src.is_file():
        return None
    content = src.read_text(encoding="utf-8")
    return frozenset(_COMMAND_DEF_RE.findall(content))


_RESERVED_HELP_RE = re.compile(
    r"REPL_RESERVED_COMMAND_HELP\b[^=]*=\s*\{(?P<body>[^}]*)\}", re.DOTALL
)
_RESERVED_KEY_RE = re.compile(r'"(/[a-z][a-z0-9_]*)"\s*:')


def extract_reserved_command_names(repo_root: Path) -> frozenset[str]:
    """Read the REPL-reserved command names from command_defs_list.py as source text.

    The owner is the flat `REPL_RESERVED_COMMAND_HELP` mapping literal; its keys are the
    names. Returns an empty set when the file or the mapping is missing, like the
    registered-name extractor's best-effort contract.
    """
    src = repo_root / "scripts" / "agent" / "commands" / "command_defs_list.py"
    if not src.is_file():
        return frozenset()
    match = _RESERVED_HELP_RE.search(src.read_text(encoding="utf-8"))
    if match is None:
        return frozenset()
    return frozenset(_RESERVED_KEY_RE.findall(match.group("body")))


def check_command_drift(
    docs_dir: Path, files: list[DocFile], repo_root: Path
) -> list[Issue]:
    """Flag doc-referenced /command names not present in _COMMANDS (WARNING).

    Best-effort: only checks a fixed set of command-name keywords (see
    _DOC_SLASH_COMMAND_RE) to avoid false positives on generic paths like
    "/opt/llm" or URL paths that happen to start with a slash. Skips lines
    marked historical -- this doc set's established convention for citing a
    removed command as migration context. Also matches multi-word commands
    (e.g. "/session rag-consistency", "/db rag rebuild-fts") by capturing
    trailing hyphen/space-joined subcommand tokens and checking both the
    bare command and progressively shorter prefixes against the registry.
    """
    registered = extract_registered_command_names(repo_root)
    if registered is None:
        return []

    issues: list[Issue] = []
    for doc in files:
        for line_no, line in enumerate(doc.lines, start=1):
            if is_historical_line(line):
                continue
            for match in _DOC_SLASH_COMMAND_RE.finditer(line):
                full = match.group(0)
                base = f"/{match.group(1)}"
                if base == "/exit":
                    continue  # REPL-reserved, not in _COMMANDS by design
                # A command is "known" if either the full multi-word form or
                # its base verb is registered — registries only track the
                # base verb (e.g. "/session"), while docs may cite a
                # subcommand (e.g. "/session rag-consistency").
                if base in registered:
                    continue
                if full in registered:
                    continue
                issues.append(
                    Issue(
                        file=doc.rel_path,
                        line_no=line_no,
                        severity="WARNING",
                        message=(
                            f"doc references {full!r} whose base command "
                            f"{base!r} is not a registered command in "
                            f"_COMMANDS (command_defs_list.py)"
                        ),
                    )
                )
    return issues


# ---------------------------------------------------------------------------
# scripts/-path and function()-reference existence -- shared because any
# domain's docs cite `scripts/...` file paths and `func_name()` calls, not
# just MCP's. Moved here from check_mcp_docs_consistency.py so
# check_rag_docs_consistency.py (and future domain checkers) can reuse them
# instead of re-implementing the same regex-vs-live-code comparison.
# ---------------------------------------------------------------------------

_PATH_REF_RE = re.compile(
    r"`((?:scripts|config|docs)/[A-Za-z0-9_./-]+\.[a-z]+)(?::(\d+))?`"
)


def check_file_path_references(
    docs_dir: Path, files: list[DocFile], repo_root: Path
) -> list[Issue]:
    """Flag backtick-quoted `scripts/...`, `config/...`, `docs/...` paths that don't exist.

    When a `path:LINE` form is used, also flags the reference if the target
    file has fewer than LINE lines (a weak but zero-false-positive check for
    stale line-number citations; it cannot confirm the line still contains
    the claimed content).
    """
    issues: list[Issue] = []
    for doc in files:
        for line_no, line in enumerate(doc.lines, start=1):
            if is_historical_line(line):
                continue
            for match in _PATH_REF_RE.finditer(line):
                rel_path, line_ref = match.group(1), match.group(2)
                target = repo_root / rel_path
                if not target.is_file():
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=line_no,
                            severity="WARNING",
                            message=(
                                f"doc references `{rel_path}` which does not "
                                f"exist in the repository (best-effort check; "
                                f"verify manually)"
                            ),
                        )
                    )
                    continue
                if line_ref is not None:
                    try:
                        actual_lines = len(
                            target.read_text(encoding="utf-8").splitlines()
                        )
                    except OSError:
                        continue
                    if int(line_ref) > actual_lines:
                        issues.append(
                            Issue(
                                file=doc.rel_path,
                                line_no=line_no,
                                severity="WARNING",
                                message=(
                                    f"doc references `{rel_path}:{line_ref}` "
                                    f"but the file only has {actual_lines} "
                                    f"lines (stale line-number citation)"
                                ),
                            )
                        )
    return issues


_FUNC_REF_RE = re.compile(
    r"`(?:[a-zA-Z_][a-zA-Z0-9_]*\.)?([a-zA-Z_][a-zA-Z0-9_]{3,})\(\)`"
)
_FUNC_DEF_RE = re.compile(
    r"^\s*(?:async\s+)?def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(", re.MULTILINE
)
_CLASS_DEF_RE = re.compile(r"^\s*class\s+([a-zA-Z_][a-zA-Z0-9_]*)", re.MULTILINE)

# Callable names that docs cite in backticks but that are defined outside
# scripts/ (standard library, third-party libraries) or that are callback
# parameter names rather than definitions, so a `def` search under scripts/
# can never find them. Keep this list to names with a verified external origin.
_EXTERNAL_CALLABLE_NAMES: frozenset[str] = frozenset(
    {
        # standard library
        "aclose",
        "append",
        "copy2",
        "fromisoformat",
        "gather",
        "getpgid",
        "getsockname",
        "ip_address",
        "isinstance",
        "loads",
        "poll",
        "read_bytes",
        "replace",
        "signal",
        "to_thread",
        "warning",
        "critical",
        # third-party libraries (PyGithub, SudachiPy)
        "Github",
        "normalized_form",
        # callback parameter names accepted by the streaming/LLM client API
        "on_token",
        "on_usage",
    }
)


def extract_defined_function_names(repo_root: Path) -> frozenset[str]:
    """Regex-extract every `def name(` / `class Name` under scripts/, plus known external callables."""
    found: set[str] = set()
    scripts_dir = repo_root / "scripts"
    if not scripts_dir.is_dir():
        return frozenset()
    for py_file in scripts_dir.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        found.update(_FUNC_DEF_RE.findall(content))
        found.update(_CLASS_DEF_RE.findall(content))
    return frozenset(found) | _EXTERNAL_CALLABLE_NAMES


def check_function_references(
    docs_dir: Path, files: list[DocFile], repo_root: Path
) -> list[Issue]:
    """Flag backtick-quoted `func_name()` / `Class.method_name()` mentions with no matching `def`.

    Best-effort: only catches a function/method name that is entirely absent
    from the codebase (e.g. renamed or never existed); cannot verify that a
    still-existing function of that name lives where the doc claims, and
    cannot distinguish same-named methods on different classes.
    """
    defined = extract_defined_function_names(repo_root)
    if not defined:
        return []

    issues: list[Issue] = []
    for doc in files:
        for line_no, line in enumerate(doc.lines, start=1):
            if is_historical_line(line):
                continue
            for match in _FUNC_REF_RE.finditer(line):
                name = match.group(1)
                if name not in defined:
                    issues.append(
                        Issue(
                            file=doc.rel_path,
                            line_no=line_no,
                            severity="WARNING",
                            message=(
                                f"doc references `{name}()` which is not "
                                f"defined anywhere under scripts/ (best-effort "
                                f"check; verify manually)"
                            ),
                        )
                    )
    return issues


# ---------------------------------------------------------------------------
# CLI reporting helper
# ---------------------------------------------------------------------------


def report_and_exit(all_issues: list[Issue]) -> int:
    """Print issues sorted by (file, line), summarize, and return the exit code."""
    errors = [i for i in all_issues if i.severity == "ERROR"]
    warnings = [i for i in all_issues if i.severity == "WARNING"]
    if all_issues:
        for issue in sorted(all_issues, key=lambda i: (i.file, i.line_no)):
            print(f"[{issue.severity}] {issue.file}:{issue.line_no}: {issue.message}")
        parts = []
        if errors:
            parts.append(f"{len(errors)} error(s)")
        if warnings:
            parts.append(f"{len(warnings)} warning(s)")
        print(f"\nFound {', '.join(parts)}.", file=sys.stderr)
    else:
        print("No issues found.")
    return 1 if errors else 0
