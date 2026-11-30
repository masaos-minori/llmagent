"""tests/mcp_servers/mdq/test_mdq_model_usage.py

Guard for REQ-004: every model defined in `scripts/mcp_servers/mdq/mdq_models.py`
must have a consumer in `scripts/` outside the module itself. The static dead-code
gate cannot catch these definitions (`vulture --min-confidence 80` reports nothing
for public definitions), so this module is the enforcement.

Stage 1 (plan Phase 1) pins the current inventory: the 9 response models listed below
have no consumer, so the removal recorded by plan row 03 is a tracked change rather
than an untracked deletion. Stage 2 is the guard that stays after the removal.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
MODELS_PATH = REPO_ROOT / "scripts" / "mcp_servers" / "mdq" / "mdq_models.py"

# The inventory pinned by plan Phase 1; removed by plan row 03.
DEAD_MODELS = frozenset(
    {
        "ParsedSectionRequest",
        "SearchDocsResponse",
        "GetChunkResponse",
        "OutlineResponse",
        "IndexPathsResponse",
        "RefreshIndexResponse",
        "IndexMetadata",
        "StatsResponse",
        "GrepDocsResponse",
    }
)


def _defined_names(path: Path) -> list[str]:
    """Class definitions in the model module, read from the AST rather than imported,
    so a deleted name reports which definition lost its consumer instead of raising at
    import time."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [node.name for node in tree.body if isinstance(node, ast.ClassDef)]


def _consumer_files() -> list[Path]:
    """Every `scripts/` `.py` file except the model module: the module itself is not a
    consumer, which is what keeps a `pass`-only placeholder from passing the guard."""
    return [p for p in (REPO_ROOT / "scripts").rglob("*.py") if p != MODELS_PATH]


@pytest.mark.repo_scan
def test_pinned_inventory_has_no_consumer_outside_the_model_module() -> None:
    """Stage 1 pin: the 9 models are defined and referenced nowhere in `scripts/`
    outside `mdq_models.py` (`docs/` is not a consumer, because AC-4 names a consumer in
    `scripts/`)."""
    defined = set(_defined_names(MODELS_PATH))
    assert DEAD_MODELS <= defined

    files = _consumer_files()
    assert files
    texts = {p: p.read_text(encoding="utf-8") for p in files}
    offenders = {
        name
        for name in DEAD_MODELS
        if any(re.search(rf"\b{name}\b", text) for text in texts.values())
    }
    assert offenders == set()


@pytest.mark.repo_scan
def test_every_defined_model_has_a_consumer_in_scripts() -> None:
    """Stage 2 guard (plan Phase 3, after row 03 removes the dead definitions): a
    definition with no consumer in `scripts/` fails here, naming the definitions in one
    assertion rather than producing several partial failures."""
    defined = _defined_names(MODELS_PATH)
    assert defined

    files = _consumer_files()
    texts = [p.read_text(encoding="utf-8") for p in files]
    without_consumer = sorted(
        name
        for name in defined
        if not any(re.search(rf"\b{name}\b", text) for text in texts)
    )
    assert without_consumer == []
