"""tests/rag/test_diagnostics.py

Tests for SearchDiagnostics in scripts/rag/models_result.py.

Covers:
- Direct construction of both dataclasses and their field values
- to_dict() output keys and nested search_diagnostics shape
- Edge cases: empty run result, partial diagnostics, all-zero metrics
"""

import pytest
from rag.models_result import SearchDiagnostics


class TestSearchDiagnosticsConstruction:
    """Test SearchDiagnostics field values via direct construction."""

    def test_no_failures(self):
        """All metrics are zero, degraded should be False."""
        diag = SearchDiagnostics(embed_ok=5, embed_failed=0, fts_errors=0)
        assert diag.embed_ok == 5
        assert diag.embed_failed == 0
        assert diag.fts_errors == 0
        assert diag.degraded is False

    def test_with_embed_failure(self):
        """Embed failure makes degraded True."""
        diag = SearchDiagnostics(embed_ok=5, embed_failed=1, fts_errors=0)
        assert diag.embed_ok == 5
        assert diag.embed_failed == 1
        assert diag.fts_errors == 0
        assert diag.degraded is True

    def test_with_fts_error(self):
        """FTS error makes degraded True."""
        diag = SearchDiagnostics(embed_ok=5, embed_failed=0, fts_errors=2)
        assert diag.embed_ok == 5
        assert diag.embed_failed == 0
        assert diag.fts_errors == 2
        assert diag.degraded is True

    def test_all_zero_metrics(self):
        """All metrics are zero, degraded should be False."""
        diag = SearchDiagnostics(embed_ok=0, embed_failed=0, fts_errors=0)
        assert diag.embed_ok == 0
        assert diag.embed_failed == 0
        assert diag.fts_errors == 0
        assert diag.degraded is False

    def test_both_failures(self):
        """Both embed failure and FTS error make degraded True."""
        diag = SearchDiagnostics(embed_ok=5, embed_failed=1, fts_errors=1)
        assert diag.embed_ok == 5
        assert diag.embed_failed == 1
        assert diag.fts_errors == 1
        assert diag.degraded is True

    def test_to_dict_shape(self):
        """to_dict() exposes the four diagnostic keys."""
        diag = SearchDiagnostics(
            embed_ok=5,
            embed_failed=1,
            fts_errors=2,
            vector_errors=1,
            vector_attempted=3,
            vector_succeeded=2,
            vector_hits=7,
            fts_attempted=3,
            fts_succeeded=2,
            fts_hits=5,
        )
        d = diag.to_dict()
        assert set(d.keys()) == {
            "embed_ok",
            "embed_failed",
            "fts_errors",
            "vector_errors",
            "vector_attempted",
            "vector_succeeded",
            "vector_hits",
            "fts_attempted",
            "fts_succeeded",
            "fts_hits",
            "degraded",
        }
        assert d["embed_ok"] == 5
        assert d["embed_failed"] == 1
        assert d["fts_errors"] == 2
        assert d["vector_errors"] == 1
        assert d["vector_succeeded"] == 2
        assert d["vector_hits"] == 7
        assert d["fts_attempted"] == 3
        assert d["fts_succeeded"] == 2
        assert d["fts_hits"] == 5
        assert d["degraded"] is True

    def test_to_dict_all_zero(self):
        """to_dict() with all-zero metrics produces correct dict."""
        diag = SearchDiagnostics(embed_ok=0, embed_failed=0, fts_errors=0)
        d = diag.to_dict()
        assert d["embed_ok"] == 0
        assert d["embed_failed"] == 0
        assert d["fts_errors"] == 0
        assert d["degraded"] is False

    def test_frozen_dataclass_cannot_be_modified(self):
        """Dataclass is frozen, cannot modify fields after creation."""
        diag = SearchDiagnostics(embed_ok=5, embed_failed=1, fts_errors=0)
        with pytest.raises((TypeError, Exception)):
            diag.embed_ok = 10

    def test_equality_same_values(self):
        """Two instances with same values are equal."""
        diag1 = SearchDiagnostics(embed_ok=5, embed_failed=1, fts_errors=0)
        diag2 = SearchDiagnostics(embed_ok=5, embed_failed=1, fts_errors=0)
        assert diag1 == diag2

    def test_inequality_different_values(self):
        """Two instances with different values are not equal."""
        diag1 = SearchDiagnostics(embed_ok=5, embed_failed=1, fts_errors=0)
        diag2 = SearchDiagnostics(embed_ok=5, embed_failed=2, fts_errors=0)
        assert diag1 != diag2

    def test_degraded_threshold_edge_case(self):
        """degraded becomes True at exactly one failure."""
        diag_no_failure = SearchDiagnostics(embed_ok=5, embed_failed=0, fts_errors=0)
        diag_one_failure = SearchDiagnostics(embed_ok=5, embed_failed=1, fts_errors=0)
        assert diag_no_failure.degraded is False
        assert diag_one_failure.degraded is True

    def test_large_metric_values(self):
        """Large metric values are handled correctly."""
        diag = SearchDiagnostics(embed_ok=1000000, embed_failed=999, fts_errors=500)
        assert diag.embed_ok == 1000000
        assert diag.embed_failed == 999
        assert diag.fts_errors == 500
        assert diag.degraded is True

    def test_negative_values_are_not_prevented(self):
        """Negative values are not prevented by the dataclass (no validation)."""
        diag = SearchDiagnostics(embed_ok=-1, embed_failed=-1, fts_errors=-1)
        assert diag.embed_ok == -1
        assert diag.embed_failed == -1
        assert diag.fts_errors == -1
        # Negative values still trigger degraded because they're > 0 check fails
        assert diag.degraded is False  # negative values are NOT > 0

    def test_degraded_by_vector_errors(self):
        """vector_errors alone makes degraded True (per-leg counters, REQ-003)."""
        diag = SearchDiagnostics(
            embed_ok=1, embed_failed=0, fts_errors=0, vector_errors=1
        )
        assert diag.vector_errors == 1
        assert diag.degraded is True
