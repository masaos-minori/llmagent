"""tests/rag/test_removed_utils_names.py

Guard tests for Plan piprev006 (delete-dead-utils-vocabulary, REQ-002/REQ-006): the
public `rag.utils` names retired by that Plan must not be reintroduced, and the nine
live helper names must stay present. The assertions target the module object, so an
`__all__` or re-export trick cannot hide a reintroduction.

Removed names by REQ:
- REQ-002: `LOG_KEY_URL`, `LOG_KEY_DOC_ID`, `LOG_KEY_CHUNK_ID`, `LOG_KEY_SOURCE_TYPE`,
  `LOG_KEY_STAGE_NAME` (no consumer since the commit that added them, `7cd0f1772`)
- REQ-003: `cosine_sim` (last production consumer `SemanticCache`, removed in `282b08f38`)
"""

from __future__ import annotations

import pytest
import rag.utils

pytestmark = pytest.mark.contract


def test_log_key_constants_removed() -> None:
    """REQ-006: none of the five logging-key constants survives on the module."""
    for name in (
        "LOG_KEY_URL",
        "LOG_KEY_DOC_ID",
        "LOG_KEY_CHUNK_ID",
        "LOG_KEY_SOURCE_TYPE",
        "LOG_KEY_STAGE_NAME",
    ):
        assert not hasattr(rag.utils, name)


def test_cosine_sim_removed() -> None:
    """REQ-006: the vector helper deleted with its suite does not survive on the module."""
    assert not hasattr(rag.utils, "cosine_sim")


def test_live_utils_surface_present() -> None:
    """REQ-007: every kept public name is still exported by the module."""
    for name in (
        "sanitize_document",
        "sanitize_field",
        "sanitize_document_full",
        "normalize_unicode",
        "floats_to_blob",
        "validate_url",
        "MIN_TEXT_LENGTH_FOR_DETECTION",
        "RAG_BLOCK_START",
        "RAG_BLOCK_END",
    ):
        assert hasattr(rag.utils, name)
