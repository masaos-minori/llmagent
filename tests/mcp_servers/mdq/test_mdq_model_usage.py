"""tests/mcp_servers/mdq/test_mdq_model_usage.py

Guard for REQ-004: every model defined in `scripts/mcp_servers/mdq/mdq_models.py`
must have a consumer in `scripts/` outside the module itself. The static dead-code
gate cannot catch these definitions (`vulture --min-confidence 80` reports nothing
for public definitions), so this module is the enforcement.

Plan Phase 1 pinned the inventory of 9 response models that had no consumer; plan row 03
removed them, and this module is the guard that keeps them from returning, per the plan's
flip of the pin into the assertion below.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract

REPO_ROOT = Path(__file__).resolve().parents[3]
MODELS_PATH = REPO_ROOT / "scripts" / "mcp_servers" / "mdq" / "mdq_models.py"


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
def test_every_defined_model_has_a_consumer_in_scripts() -> None:
    """Guard (plan Phase 3, after row 03 removed the 9 consumer-less definitions): a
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
