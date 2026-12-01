"""Shared helpers for the `check_docs_*` policy checkers.

Leaf nodes extracted from `tools/check_docs_content_policy.py` by
`tools/split_module_nodes.py extract`: the auto-generated guard-comment predicates.
Kept import-cycle free — this module
depends only on the standard library, and the checkers import from it.
"""

from __future__ import annotations


def _is_guard_start(line: str) -> bool:
    """Return True if *line* opens an auto-generated guarded block.

    Recognizes any line starting with `<!-- AUTO-GENERATED` — not only the
    exact bare `<!-- AUTO-GENERATED -->` string — so the real guard-comment
    format `tools/generate_reference_table.py` emits (e.g. `<!--
    AUTO-GENERATED: generate_reference_table.py port-tool-reference -->`) is
    recognized.
    """
    return line.strip().startswith("<!-- AUTO-GENERATED")


def _is_guard_end(line: str) -> bool:
    """Return True if *line* closes an auto-generated guarded block."""
    return line.strip().startswith("<!-- END AUTO-GENERATED")
