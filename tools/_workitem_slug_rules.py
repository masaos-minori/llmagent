"""tools/_workitem_slug_rules.py

Owns the Issue filename slug rule shared by tools/generate_workitem.py and
tools/check_workitem_structure.py: the canonical slug regex, the four-word cap, the
title normalizer, the three-part Issue filename parser, and the `filename-slug`
finding builder. The rule text itself stays in skills/issue-creator/SKILL.md; this
module encodes it so the generator and the checker cannot drift apart.
Not a CLI; each finder takes the document path and the repository root in from the
caller and returns finding dicts shaped like the checker's own rules. The scope
decision (Issue kind, not archived) stays with the caller.
"""

from __future__ import annotations

import re
from pathlib import Path

ISSUE_SLUG_RE = re.compile(r"[a-z0-9]+(?:[_-][a-z0-9]+){0,3}")
ISSUE_SLUG_MAX_WORDS = 4

_NON_SLUG_RUN_RE = re.compile(r"[^a-z0-9]+")
_WORD_RUN_RE = re.compile(r"[-_]+")
_STEM_PARTS_RE = re.compile(r"^(\d{8}-\d{6})_([a-z0-9]+)_(.+)$")
_ISSUE_ID_RE = re.compile(r"(?=[a-z0-9]*[a-z])[a-z0-9]+")


def normalize_issue_slug(title: str) -> str:
    """Return the canonical Issue filename slug for *title*, or `""` when it yields none.

    Lowercases the stripped title, maps every run of characters outside `[a-z0-9]` to a
    single `-`, then keeps the first `ISSUE_SLUG_MAX_WORDS` words. Refusing an empty
    result is the caller's decision: this module does not know the caller's error type.
    """
    collapsed = _NON_SLUG_RUN_RE.sub("-", title.strip().lower())
    words = [word for word in _WORD_RUN_RE.split(collapsed) if word]
    return "-".join(words[:ISSUE_SLUG_MAX_WORDS])


def parse_issue_filename(filename: str) -> tuple[str, str, str] | None:
    """Return `(timestamp, id, slug)` for a three-part Issue filename, or None.

    Names that return None: one without all three `{timestamp}_{id}_{slug}` parts (the
    `{timestamp}_unknowns.md` follow-ups, a `20260104-000000_issue.md`-shaped name), and
    one whose id has no letter, such as the `01` sequence id of `{timestamp}_01_risks.md`.
    """
    match = _STEM_PARTS_RE.match(filename.removesuffix(".md"))
    if match is None:
        return None
    timestamp, issue_id, slug = match.groups()
    if _ISSUE_ID_RE.fullmatch(issue_id) is None:
        return None
    return timestamp, issue_id, slug


def find_filename_slug_findings(doc_path: Path, root: Path) -> list[dict[str, str]]:
    """Return the `filename-slug` finding for *doc_path*, or an empty list.

    Names the parser cannot read and slugs that already full-match `ISSUE_SLUG_RE`
    report nothing, so a compliant or unparseable filename never lands in this category.
    """
    parsed = parse_issue_filename(doc_path.name)
    if parsed is None:
        return []
    _, _, slug = parsed
    if ISSUE_SLUG_RE.fullmatch(slug) is not None:
        return []
    return [
        {
            "category": "filename-slug",
            "file": doc_path.relative_to(root).as_posix(),
            "detail": (
                f"issue filename slug {slug!r} is outside the rule "
                r"[a-z0-9]+(?:[_-][a-z0-9]+){0,3}"
                f" (at most {ISSUE_SLUG_MAX_WORDS} words)"
            ),
        }
    ]
