#!/usr/bin/env python3
"""scripts/agent/memory/fts_query.py — FTS5 query builder for the canonical event table."""

import re

_CANONICAL_FTS_COLUMNS = ("content", "summary")


def build_fts_query(text: str) -> str:
    """Build FTS5 MATCH query with token quoting to escape reserved terms.

    All tokens are double-quoted to escape AND/OR/NOT/NEAR as literals.
    Tokens are matched against the canonical event columns, so the query is scoped to content and
    summary; the canonical FTS table has no tags column. The user text is treated as data, so a token
    that reads as FTS5 syntax cannot change the query structure.
    """
    tokens = re.findall(r"\w+", text)
    if not tokens:
        return '""'
    clauses = [
        f'{column}:"{token}"' for token in tokens for column in _CANONICAL_FTS_COLUMNS
    ]
    return " OR ".join(clauses)
