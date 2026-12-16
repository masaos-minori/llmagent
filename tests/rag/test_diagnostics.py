"""tests/rag/test_diagnostics.py

Tests for PipelineDiagnostics and SearchDiagnostics in scripts/rag/diagnostics.py.

Covers:
- Direct construction of both dataclasses and their field values
- to_dict() output keys and nested search_diagnostics shape
- Edge cases: empty run result, partial diagnostics, all-zero metrics
"""

import pytest
from rag.diagnostics import PipelineDiagnostics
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


class TestPipelineDiagnosticsConstruction:
    """Test PipelineDiagnostics field values via direct construction."""

    def test_basic(self):
        """Basic case: some embeddings ok, some failures."""
        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=5, embed_failed=1, fts_errors=2
            )
        )
        assert isinstance(diag.search_diagnostics, SearchDiagnostics)
        assert diag.search_diagnostics.embed_ok == 5
        assert diag.search_diagnostics.embed_failed == 1
        assert diag.search_diagnostics.fts_errors == 2
        assert diag.search_diagnostics.degraded is True

    def test_no_failures(self):
        """No failures: degraded should be False."""
        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=10, embed_failed=0, fts_errors=0
            )
        )
        assert diag.search_diagnostics.embed_ok == 10
        assert diag.search_diagnostics.embed_failed == 0
        assert diag.search_diagnostics.fts_errors == 0
        assert diag.search_diagnostics.degraded is False

    def test_all_zero(self):
        """All zero metrics: degraded should be False."""
        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=0, embed_failed=0, fts_errors=0
            )
        )
        assert diag.search_diagnostics.embed_ok == 0
        assert diag.search_diagnostics.embed_failed == 0
        assert diag.search_diagnostics.fts_errors == 0
        assert diag.search_diagnostics.degraded is False

    def test_to_dict_shape(self):
        """to_dict() exposes the pipeline-level keys plus search_diagnostics."""
        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=5, embed_failed=1, fts_errors=2
            )
        )
        d = diag.to_dict()
        expected_keys = {
            "stage_results",
            "timings",
            "fetch_result",
            "fusion_mode",
            "fallback_count",
            "fallback_reasons",
            "refiner_fallback_count",
            "refiner_returned_empty",
            "refiner_exception_count",
            "refiner_exception",
            "search_diagnostics",
        }
        assert set(d.keys()) == expected_keys
        sd = d["search_diagnostics"]
        assert set(sd.keys()) == {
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
        assert sd["embed_ok"] == 5
        assert sd["embed_failed"] == 1
        assert sd["fts_errors"] == 2
        assert sd["degraded"] is True

    def test_to_dict_nested_identity(self):
        """to_dict() nested dict keys match SearchDiagnostics.to_dict() output."""
        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=3, embed_failed=0, fts_errors=0
            )
        )
        pipeline_dict = diag.to_dict()
        search_dict = diag.search_diagnostics.to_dict()
        assert pipeline_dict["search_diagnostics"] == search_dict

    def test_frozen_dataclass_cannot_be_modified(self):
        """Dataclass is frozen, cannot modify fields after creation."""
        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=5, embed_failed=1, fts_errors=0
            )
        )
        with pytest.raises((TypeError, Exception)):
            diag.search_diagnostics = None

    def test_equality_same_values(self):
        """Two instances with same values are equal."""
        diag1 = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=5, embed_failed=1, fts_errors=2
            )
        )
        diag2 = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=5, embed_failed=1, fts_errors=2
            )
        )
        assert diag1 == diag2

    def test_inequality_different_values(self):
        """Two instances with different values are not equal."""
        diag1 = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=5, embed_failed=1, fts_errors=2
            )
        )
        diag2 = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=6, embed_failed=1, fts_errors=2
            )
        )
        assert diag1 != diag2

    def test_degraded_threshold_pipeline_level(self):
        """degraded becomes True at exactly one failure at pipeline level."""
        diag_no_failure = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=5, embed_failed=0, fts_errors=0
            )
        )
        diag_one_failure = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=5, embed_failed=1, fts_errors=0
            )
        )
        assert diag_no_failure.search_diagnostics.degraded is False
        assert diag_one_failure.search_diagnostics.degraded is True

    def test_large_metric_values(self):
        """Large metric values are handled correctly."""
        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=1000000, embed_failed=999, fts_errors=500
            )
        )
        assert diag.search_diagnostics.embed_ok == 1000000
        assert diag.search_diagnostics.embed_failed == 999
        assert diag.search_diagnostics.fts_errors == 500
        assert diag.search_diagnostics.degraded is True

    def test_negative_values_at_pipeline_level(self):
        """Negative values at pipeline level don't trigger degraded."""
        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=-1, embed_failed=-1, fts_errors=-1
            )
        )
        assert diag.search_diagnostics.embed_ok == -1
        assert diag.search_diagnostics.embed_failed == -1
        assert diag.search_diagnostics.fts_errors == -1
        assert diag.search_diagnostics.degraded is False  # negative values are NOT > 0

    def test_mixed_positive_and_negative_values(self):
        """Mixed positive and negative values: only positive triggers degraded."""
        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(
                embed_ok=5, embed_failed=-1, fts_errors=0
            )
        )
        assert diag.search_diagnostics.embed_ok == 5
        assert diag.search_diagnostics.embed_failed == -1
        assert diag.search_diagnostics.fts_errors == 0
        assert diag.search_diagnostics.degraded is False  # -1 is NOT > 0

    def test_disabled_and_skipped_stages_not_counted(self):
        """fallback_count and fallback_reasons cover degraded stages only."""
        from rag.stage import StageResult

        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(),
            stage_results=(
                StageResult(
                    stage_name="MqeStage",
                    status="disabled",
                    elapsed_seconds=0.0,
                    fallback_reason="use_mqe=False",
                ),
                StageResult(
                    stage_name="SearchStage",
                    status="degraded",
                    elapsed_seconds=0.1,
                    fallback_reason="search leg failure",
                ),
                StageResult(
                    stage_name="FusionStage",
                    status="skipped",
                    elapsed_seconds=0.0,
                    fallback_reason="dependency_failed:SearchStage",
                ),
            ),
        )
        d = diag.to_dict()
        assert d["fallback_count"] == 1
        assert d["fallback_reasons"] == ["search leg failure"]

    def test_refiner_degraded_counted_by_enum_name(self):
        """The refiner counter matches the RefinerStageName.REFINER value."""
        from rag.enums import RefinerStageName
        from rag.stage import StageResult

        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(),
            stage_results=(
                StageResult(
                    stage_name=RefinerStageName.REFINER.value,
                    status="degraded",
                    elapsed_seconds=0.2,
                    fallback_reason="refiner_returned_empty",
                ),
            ),
        )
        d = diag.to_dict()
        assert d["refiner_fallback_count"] == 1
        assert d["refiner_returned_empty"] == 1
        assert d["fallback_count"] == 1

    def test_mixed_stage_name_vocabulary_counts_refiner_only(self):
        """Only the RefinerStageName.REFINER record feeds the refiner counters."""
        from rag.enums import RefinerStageName
        from rag.stage import StageResult

        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(),
            stage_results=(
                StageResult(
                    stage_name="SearchStage",
                    status="degraded",
                    elapsed_seconds=0.1,
                    fallback_reason="search leg failure",
                ),
                StageResult(
                    stage_name=RefinerStageName.REFINER.value,
                    status="degraded",
                    elapsed_seconds=0.2,
                    fallback_reason="refiner_returned_empty",
                ),
            ),
        )
        d = diag.to_dict()
        assert d["refiner_fallback_count"] == 1
        assert d["refiner_returned_empty"] == 1
        assert d["fallback_count"] == 2
        assert d["fallback_reasons"] == [
            "search leg failure",
            "refiner_returned_empty",
        ]

    def test_class_named_refiner_record_counts_zero(self):
        """Contract: a class-named refiner record yields zero refiner counters."""
        from rag.stage import StageResult

        diag = PipelineDiagnostics(
            search_diagnostics=SearchDiagnostics(),
            stage_results=(
                StageResult(
                    stage_name="AugmentRefiner",
                    status="degraded",
                    elapsed_seconds=0.1,
                    fallback_reason="refiner_returned_empty",
                ),
            ),
        )
        d = diag.to_dict()
        assert d["refiner_fallback_count"] == 0
        assert d["refiner_returned_empty"] == 0
        assert d["refiner_exception_count"] == 0
        assert d["fallback_count"] == 1
