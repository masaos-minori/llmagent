"""tests/rag/test_removed_repository_api.py

Guard tests for Plan piprev005 (unconsumed-repository-api, REQ-003/REQ-006): the
module-level retrieval entry points retired from `rag.repository` must not be
reintroduced, while the `RagRepository` methods production uses stay present.
The assertions target the module object, which is what distinguishes a deleted
module-level function from a surviving same-named method (the convention of
`tests/agent/test_rag_get_cfg.py`'s `hasattr` guards).

Removed names by REQ:
- REQ-003: `vector_search` (zero consumers at HEAD)
- REQ-004: `fts_search` (test-only consumers, moved to the method)
- REQ-005: `fetch_full_document` (unreachable from production; expansion capability)
"""

from __future__ import annotations

import pytest
import rag.repository
from rag.repository import RagRepository

pytestmark = pytest.mark.contract


def test_removed_repository_names_not_reintroduced() -> None:
    """REQ-006: the module keeps the class API and none of the deleted delegates."""
    assert not hasattr(rag.repository, "vector_search")
    assert not hasattr(rag.repository, "fts_search")
    assert not hasattr(rag.repository, "fetch_full_document")
    assert hasattr(RagRepository, "vector_search")
    assert hasattr(RagRepository, "fts_search")
