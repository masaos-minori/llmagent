#!/usr/bin/env python3
"""scripts/mcp_servers/mdq/parser.py

Hierarchy-aware Markdown parsing — heading-based section extraction.

Produces section records with:
- heading, heading_level, heading_path, content, start_line, end_line, ordinal, parent_heading

Supported Markdown features:
- ATX headings (## Heading) — all levels 1-6
- Fenced code blocks (```, ~~~) — # inside fences are not headings
- Content inside a fence is not part of the section body, so it is not indexed and not searchable.
- Content before first heading (as <root> section)
- Repeated heading names (distinct chunk identities via ordinal)
- Nested heading hierarchy (heading_path includes ancestors)
- Optional YAML frontmatter (parsed, stripped from sections, and its `tags` field
  extracted as document-level tags). Frontmatter whose YAML fails to parse stays
  non-blocking (empty tags, parsing continues) and is reported as a structured
  warning record: the codes and counts returned by `parse_markdown`. The record
  carries no path at all, so no absolute path can enter it.
- Malformed headings (ignored)

Unsupported Markdown features:
- Setext-style headings (===, --- underlines)
- Inline tags (<del>, <ins>, etc.) — not parsed
- HTML blocks — not parsed, treated as plain text
- MDX — not supported
- GFM tables — not parsed (but not required for section extraction)

Fallback behavior for unsupported syntax:
- Unsupported syntax may cause heading misclassification. For example,
  a Setext-style heading (text followed by === underline) will be treated
  as plain text with no heading level, and its content will be included
  in the preceding section rather than creating a new one.
- HTML headings (<h1>, <h2>) are not recognized — content is treated as plain text.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from mcp_servers.mdq.mdq_models import ParsedSection, ParseMarkdownRequest

if TYPE_CHECKING:
    from mcp_servers.mdq.mdq_service import MdqService

logger = logging.getLogger(__name__)


# Markdown defines heading levels 1 to 6
_MAX_HEADING_LEVEL = 6


async def parse_markdown(
    service: MdqService, req: ParseMarkdownRequest
) -> tuple[list[ParsedSection], list[str], dict[str, Any]]:
    """Parse a Markdown file and return its sections, tags, and warning record.

    Returns a tuple of `(sections, tags, frontmatter_warning)`. Each section dict has
    keys: heading, heading_level, heading_path, content, start_line, end_line, ordinal,
    parent_heading. `tags` is the normalized `list[str]` extracted from the optional
    YAML frontmatter's `tags` field (accepting either a YAML list or a comma-separated
    string); it is an empty list when there is no frontmatter, no `tags` field, or the
    frontmatter/tags value is malformed.

    `frontmatter_warning` is the record the indexer copies into a FileOutcome:
    `warning_codes` (empty unless the frontmatter YAML failed to parse, in which case
    it carries `invalid_frontmatter`), `warning_count`, and `char_count` — the decoded
    characters read from the file, kept distinct from the byte gate measured in
    `scripts/mcp_servers/mdq/indexer.py` (REQ-004). The record carries codes and counts
    only, never a path.
    """
    logger.info("Parsing Markdown file: %s", req.path)
    path = Path(req.path)
    if not path.exists():
        raise FileNotFoundError(f"Markdown file not found: {req.path}")

    content = path.read_text(encoding="utf-8")
    sections, frontmatter_tags, frontmatter_warning_codes = parse_sections(content)
    if frontmatter_warning_codes:
        logger.warning(
            "Invalid frontmatter in Markdown file: %s (%s)",
            req.path,
            ", ".join(frontmatter_warning_codes),
        )
    frontmatter_warning: dict[str, Any] = {
        "warning_codes": frontmatter_warning_codes,
        "warning_count": len(frontmatter_warning_codes),
        "char_count": len(content),
    }
    return sections, frontmatter_tags, frontmatter_warning


def parse_sections(content: str) -> tuple[list[ParsedSection], list[str], list[str]]:
    """Split Markdown text into `(sections, tags, frontmatter_warning_codes)`.

    Each section also carries `content_line_numbers`, the source line of every line of
    its `content`; `end_line` is the last source line before the next heading.
    """
    lines = content.splitlines()

    sections: list[ParsedSection] = []
    frontmatter_tags: list[str] = []
    frontmatter_warning_codes: list[str] = []
    in_fence = False
    fence_char = ""
    current_section: dict | None = None
    heading_stack: list[tuple[int, str]] = []  # (level, heading_text)
    ordinal_counter: dict[tuple[int, str], int] = {}  # (level, parent_path) -> count

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.rstrip()

        # Handle fenced code blocks
        if stripped.startswith("```") or stripped.startswith("~~~"):
            if not in_fence:
                in_fence = True
                fence_char = stripped[:3]
                i += 1
                continue
            elif stripped.startswith(fence_char):
                in_fence = False
                fence_char = ""
                i += 1
                continue

        # Skip fenced code block content
        if in_fence:
            i += 1
            continue

        # Check for frontmatter delimiter (only at start of file)
        if i == 0 and stripped == "---":
            frontmatter_result = _try_parse_frontmatter(lines, i)
            if frontmatter_result is not None:
                frontmatter_tags, i, frontmatter_warning_codes = frontmatter_result
                continue

        # Check for ATX heading inside fenced code blocks are already skipped above
        heading_info = _parse_atx_heading(stripped)
        if heading_info is not None:
            heading_level_val, heading_text_val = heading_info
            heading_match = True
        else:
            heading_level_val = 0
            heading_text_val = ""
            heading_match = False

        # If not a valid heading, treat as section content
        if not heading_match:
            if current_section is None:
                # Start new <root> section for content before first heading
                current_section = {
                    "heading": "<root>",
                    "heading_level": 0,
                    "heading_path": "",
                    "content_lines": [],
                    "line_numbers": [],
                    "start_line": i + 1,
                    "parent_heading": None,
                }
            current_section["content_lines"].append(line)
            current_section["line_numbers"].append(i + 1)
            i += 1
            continue

        # Save previous section before starting a new one.
        if current_section is not None and current_section["content_lines"]:
            _save_section_if_has_content(current_section, sections, i)

        # Update heading stack (pop ancestors of this level)
        while heading_stack and heading_stack[-1][0] >= heading_level_val:
            heading_stack.pop()

        # Build heading path from ancestors
        heading_path = " > ".join(h[1] for h in heading_stack) if heading_stack else ""

        parent_heading = heading_stack[-1][1] if heading_stack else None

        # Ordinal: rank among same-level headings under the same parent path
        ordinal_key = (heading_level_val, heading_path if heading_path else "<root>")
        ordinal_counter[ordinal_key] = ordinal_counter.get(ordinal_key, 0) + 1

        current_section = {
            "heading": heading_text_val,
            "heading_level": heading_level_val,
            "heading_path": heading_path,
            "content_lines": [],
            "line_numbers": [],
            "start_line": i + 1,
            "parent_heading": parent_heading,
            "ordinal": ordinal_counter[ordinal_key],
        }

        # Update heading stack with this heading
        heading_stack.append((heading_level_val, heading_text_val))

        i += 1

    # Save the last section
    if current_section is not None and current_section["content_lines"]:
        _save_section_if_has_content(current_section, sections, len(lines))

    return sections, frontmatter_tags, frontmatter_warning_codes


def _try_parse_frontmatter(
    lines: list[str], index: int
) -> tuple[list[str], int, list[str]] | None:
    """Parse a YAML frontmatter block starting at `lines[index]` (a "---" line).

    Returns `(tags, next_index, warning_codes)` when a closing "---" delimiter is
    found: `tags` is the normalized `list[str]` extracted from the frontmatter's
    `tags` field (accepting either a YAML list or a comma-separated string; empty
    when the field is absent, malformed, or the frontmatter YAML itself fails to
    parse), `next_index` is the line index just past the closing delimiter, for the
    caller to resume scanning from, and `warning_codes` carries `invalid_frontmatter`
    when the frontmatter YAML failed to parse and is empty otherwise — the failure is
    recorded as a structured warning, not raised (REQ-007).

    Returns `None` when no closing "---" delimiter exists in the remainder of
    the file — the line at `index` is then not frontmatter and must be treated
    as ordinary content by the caller.
    """
    j = index + 1
    while j < len(lines) and lines[j].rstrip() != "---":
        j += 1
    if j >= len(lines) or lines[j].rstrip() != "---":
        return None

    # Capture and parse frontmatter (lines index+1 to j-1) for tags
    frontmatter_text = "\n".join(lines[index + 1 : j])
    warning_codes: list[str] = []
    try:
        fm_data = yaml.safe_load(frontmatter_text)
    except yaml.YAMLError:
        fm_data = None
        warning_codes.append("invalid_frontmatter")

    raw_tags = fm_data.get("tags") if isinstance(fm_data, dict) else None

    if isinstance(raw_tags, list):
        tags = [str(t).strip() for t in raw_tags if str(t).strip()]
    elif isinstance(raw_tags, str):
        tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
    else:
        tags = []

    # Skip frontmatter (lines index to j inclusive)
    return tags, j + 1, warning_codes


def _finalize_section(section: dict, end_line: int) -> ParsedSection:
    """Convert a raw section dict to a finalized ParsedSection."""
    raw = "\n".join(section["content_lines"])
    content = raw.strip()
    # Lines removed by the leading strip shift the first stored line down.
    skipped = raw[: len(raw) - len(raw.lstrip())].count("\n")
    count = content.count("\n") + 1 if content else 0
    return {
        "heading": section["heading"],
        "heading_level": section["heading_level"],
        "heading_path": section["heading_path"],
        "content": content,
        "start_line": section["start_line"],
        "end_line": end_line,
        "ordinal": section.get("ordinal", 0),
        "parent_heading": section["parent_heading"],
        "content_line_numbers": section["line_numbers"][skipped : skipped + count],
    }


def _save_section_if_has_content(
    section: dict, sections: list[ParsedSection], end_line: int
) -> None:
    """Append a finalized section if it has non-empty content.

    For <root> sections, verifies the finalized content is non-empty because
    a lone blank line yields a non-empty content_lines list but empty content.
    """
    finalized = _finalize_section(section, end_line)
    if section["heading"] != "<root>" or finalized["content"]:
        sections.append(finalized)


def _parse_atx_heading(line: str) -> tuple[int, str] | None:
    """Parse an ATX-style heading. Returns (level, text) or None."""
    if not line.startswith("#"):
        return None
    level = 0
    for ch in line:
        if ch == "#":
            level += 1
        else:
            break
    if level <= _MAX_HEADING_LEVEL and len(line) > level and line[level] == " ":
        text = line[level + 1 :].strip()
        return (level, text)
    return None
