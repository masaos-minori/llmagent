#!/usr/bin/env python3

"""tests/test_memory_types.py
Unit tests for agent/memory/types.py — SourceType and EmbeddingResult.

The retired DTOs this file used to assert (`MemoryEntry`, `MemoryQuery`, `MemoryHit`) have no
canonical replacement shape, so the retained coverage is the vocabulary and the embedding outcome.
"""

from __future__ import annotations

import pytest
from agent.memory.types import EmbeddingResult, SourceType

# ── SourceType ──


class TestSourceType:
    def test_source_type_values(self):
        assert SourceType.CONVERSATION == "conversation"
        assert SourceType.DECISION == "decision"
        assert SourceType.RULE == "rule"
        assert SourceType.FAILURE == "failure"

    def test_source_type_str_comparison(self):
        assert SourceType.RULE is not None
        assert str(SourceType.RULE) == "rule"

    def test_source_type_from_string_valid(self):
        val = SourceType("conversation")
        assert val == SourceType.CONVERSATION

    def test_source_type_from_string_invalid_raises(self):
        with pytest.raises(ValueError):
            SourceType("nonexistent")


# ── EmbeddingResult ──


class TestEmbeddingResult:
    def test_embedding_result_success_with_embedding(self):
        result = EmbeddingResult(success=True, embedding=[0.1, 0.2, 0.3])
        assert result.success is True
        assert result.embedding == [0.1, 0.2, 0.3]
        assert result.error_kind is None

    def test_embedding_result_failure_no_embedding(self):
        result = EmbeddingResult(success=False, error_kind="timeout")
        assert result.success is False
        assert result.embedding is None
        assert result.error_kind == "timeout"

    def test_embedding_result_failure_disabled(self):
        result = EmbeddingResult(success=False, error_kind="disabled")
        assert result.error_kind == "disabled"

    def test_embedding_result_failure_circuit_open(self):
        result = EmbeddingResult(success=False, error_kind="circuit_open")
        assert result.error_kind == "circuit_open"
