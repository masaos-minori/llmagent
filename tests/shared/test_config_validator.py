"""tests/test_config_validator.py — Startup validator for RAG config cross-file consistency."""

import pytest
from shared.config_validator import RagConfigValidator


class TestRagConfigValidator:
    def setup_method(self) -> None:
        self.validator = RagConfigValidator()

    def test_ok_no_errors(self) -> None:
        result = self.validator.validate({})
        assert result.ok is True
        assert len(result.errors) == 0

    def test_use_rrf_false_warning(self) -> None:
        result = self.validator.validate(
            {
                "use_rrf": False,
            }
        )
        assert len(result.warnings) == 1
        assert "use_rrf=false" in result.warnings[0]

    def test_use_rrf_true_no_warning(self) -> None:
        result = self.validator.validate(
            {
                "use_rrf": True,
            }
        )
        assert len(result.warnings) == 0

    def test_rrf_k_below_minimum_rejected(self) -> None:
        result = self.validator.validate({"rrf_k": -1})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "rrf_k" in result.errors[0]
        assert "must be >= 1, got -1" in result.errors[0]

    def test_rrf_k_zero_rejected(self) -> None:
        result = self.validator.validate({"rrf_k": 0})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "rrf_k" in result.errors[0]
        assert "must be >= 1, got 0" in result.errors[0]

    def test_rrf_k_non_int_rejected(self) -> None:
        result = self.validator.validate({"rrf_k": "60"})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "rrf_k" in result.errors[0]
        assert "must be an integer" in result.errors[0]

    def test_rrf_k_bool_rejected(self) -> None:
        result = self.validator.validate({"rrf_k": True})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "rrf_k" in result.errors[0]
        assert "must be an integer" in result.errors[0]

    def test_rrf_k_boundary_accepted(self) -> None:
        result = self.validator.validate({"rrf_k": 1})
        assert result.ok is True
        assert len(result.errors) == 0
        result = self.validator.validate({"rrf_k": 60})
        assert result.ok is True
        assert len(result.errors) == 0

    def test_rrf_k_absent_is_not_checked(self) -> None:
        result = self.validator.validate({})
        assert result.ok is True
        assert len(result.errors) == 0
        assert len(result.warnings) == 0

    def test_multiple_errors(self) -> None:
        result = self.validator.validate(
            {
                "use_rrf": False,
                "semantic_cache_threshold": 0.2,
            }
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert len(result.warnings) == 1
        assert "semantic_cache_threshold" in result.errors[0]
        assert "use_rrf" in result.warnings[0]

    def test_no_rag_key(self) -> None:
        result = self.validator.validate({})
        assert result.ok is True

    def test_flat_shape_uses_root_dict(self) -> None:
        result = self.validator.validate(
            {
                "use_rrf": False,
                "semantic_cache_threshold": 0.2,
            }
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert len(result.warnings) == 1
        assert "semantic_cache_threshold" in result.errors[0]
        assert "use_rrf" in result.warnings[0]

    def test_flat_config_semantic_cache_max_size_present_error(self) -> None:
        result = self.validator.validate(
            {
                "semantic_cache_max_size": 100,
            }
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert "semantic_cache_max_size" in result.errors[0]

    def test_flat_config_use_rrf_false_warning(self) -> None:
        result = self.validator.validate(
            {
                "use_rrf": False,
            }
        )
        assert len(result.warnings) == 1
        assert "use_rrf=false" in result.warnings[0]

    def test_nested_config_semantic_cache_max_size_present_error(self) -> None:
        result = self.validator.validate(
            {
                "semantic_cache_max_size": 100,
            }
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert "semantic_cache_max_size" in result.errors[0]

    def test_use_semantic_cache_present_error(self) -> None:
        result = self.validator.validate(
            {
                "use_semantic_cache": True,
            }
        )
        assert result.ok is False
        assert "use_semantic_cache" in result.errors[0]

    def test_semantic_cache_threshold_present_error(self) -> None:
        result = self.validator.validate(
            {
                "semantic_cache_threshold": 0.92,
            }
        )
        assert result.ok is False
        assert "semantic_cache_threshold" in result.errors[0]

    def test_all_three_removed_keys_produce_one_combined_error(self) -> None:
        result = self.validator.validate(
            {
                "use_semantic_cache": True,
                "semantic_cache_threshold": 0.92,
                "semantic_cache_max_size": 100,
            }
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert "use_semantic_cache" in result.errors[0]
        assert "semantic_cache_threshold" in result.errors[0]
        assert "semantic_cache_max_size" in result.errors[0]

    def test_mqe_prompt_template_non_string_error(self) -> None:
        result = self.validator.validate({"mqe_prompt_template": 123})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "mqe_prompt_template" in result.errors[0]

    def test_rerank_prompt_template_non_string_error(self) -> None:
        result = self.validator.validate({"rerank_prompt_template": True})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "rerank_prompt_template" in result.errors[0]

    def test_prompt_template_string_passes(self) -> None:
        result = self.validator.validate(
            {"mqe_prompt_template": "Expand query: {query}"}
        )
        assert result.ok is True
        assert len(result.errors) == 0

    def test_missing_prompt_templates_do_not_error(self) -> None:
        result = self.validator.validate({})
        assert result.ok is True
        assert len(result.errors) == 0

    def test_non_string_mqe_prompt_template_rejected(self) -> None:
        result = self.validator.validate(
            {
                "mqe_prompt_template": 123,
                "rerank_prompt_template": "Rerank results for: {query}",
            }
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert "mqe_prompt_template" in result.errors[0]

    def test_non_string_rerank_prompt_template_rejected(self) -> None:
        result = self.validator.validate(
            {
                "mqe_prompt_template": "Expand query: {query}",
                "rerank_prompt_template": True,
            }
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert "rerank_prompt_template" in result.errors[0]


@pytest.mark.integration
def test_integration_rag_validator_real_config() -> None:
    """REQ-007: real config/agent.toml passes RagConfigValidator with zero errors."""
    from pathlib import Path

    from shared.config_loader import ConfigLoader
    from shared.config_validator import RagConfigValidator

    config_dir = Path(__file__).resolve().parent.parent.parent / "config"
    loader = ConfigLoader(config_dir=config_dir)
    cfg = loader.load_all(strict=True)

    result = RagConfigValidator().validate(cfg)
    assert result.ok is True
    assert len(result.errors) == 0


class TestRemovedRagDelegationKeys:
    """REQ-003: the remote RAG delegation keys are rejected, not translated."""

    def setup_method(self) -> None:
        self.validator = RagConfigValidator()

    @pytest.mark.parametrize(
        "key",
        [
            "rag_query_service_url",
            "rag_auth_token",
            "rag_identity_mismatch_policy",
            "rag_pipeline_service_url",
        ],
    )
    def test_removed_rag_delegation_keys_are_rejected(self, key: str) -> None:
        result = self.validator.validate({key: "x"})
        assert result.ok is False
        assert len(result.errors) == 1
        assert key in result.errors[0]

    def test_all_removed_keys_are_named_together(self) -> None:
        result = self.validator.validate(
            {
                "rag_query_service_url": "http://x",
                "rag_auth_token": "t",
                "rag_identity_mismatch_policy": "reject",
                "rag_pipeline_service_url": "http://y",
            }
        )
        assert len(result.errors) == 1
        for key in (
            "rag_query_service_url",
            "rag_auth_token",
            "rag_identity_mismatch_policy",
            "rag_pipeline_service_url",
        ):
            assert key in result.errors[0]

    def test_config_without_removed_keys_stays_valid(self) -> None:
        result = self.validator.validate({})
        assert result.ok is True
        assert len(result.errors) == 0

    def test_sqlite_timeout_below_minimum_rejected(self) -> None:
        result = self.validator.validate({"sqlite_timeout": 0})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "sqlite_timeout" in result.errors[0]

    def test_sqlite_timeout_negative_rejected(self) -> None:
        result = self.validator.validate({"sqlite_timeout": -1})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "sqlite_timeout" in result.errors[0]

    def test_sqlite_timeout_non_int_rejected(self) -> None:
        result = self.validator.validate({"sqlite_timeout": "30"})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "sqlite_timeout" in result.errors[0]

    def test_sqlite_timeout_bool_rejected(self) -> None:
        result = self.validator.validate({"sqlite_timeout": True})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "sqlite_timeout" in result.errors[0]

    def test_sqlite_timeout_boundary_accepted(self) -> None:
        result = self.validator.validate({"sqlite_timeout": 1})
        assert result.ok is True

    def test_sqlite_timeout_absent_is_not_checked(self) -> None:
        result = self.validator.validate({})
        assert result.ok is True
        assert len(result.errors) == 0


class TestCapacityBlockRule:
    """REQ-002, AC-2: capacity keys are checked for unit, direction, and owner equality."""

    def setup_method(self) -> None:
        self.validator = RagConfigValidator()

    def test_mapping_without_capacity_keys_reports_nothing(self) -> None:
        result = self.validator.validate({"chunk_size": 100, "sqlite_timeout": 30})
        assert result.ok is True
        assert len(result.errors) == 0

    def test_unit_suffixed_pair_is_accepted(self) -> None:
        result = self.validator.validate(
            {"db_size_warning_mb": 64, "db_size_critical_mb": 256}
        )
        assert result.ok is True

    def test_high_water_direction_violation_is_rejected(self) -> None:
        result = self.validator.validate(
            {"db_size_warning_mb": 256, "db_size_critical_mb": 64}
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert "db_size" in result.errors[0]
        assert "severity direction" in result.errors[0]

    def test_free_disk_direction_violation_is_rejected(self) -> None:
        # Free disk worsens as the value falls, so warning must sit above critical.
        result = self.validator.validate(
            {"free_disk_warning_mb": 128, "free_disk_critical_mb": 512}
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert "free_disk" in result.errors[0]
        assert "must be above critical" in result.errors[0]

    def test_non_canonical_unit_is_rejected(self) -> None:
        result = self.validator.validate(
            {"wal_size_warning_kb": 64, "wal_size_critical_kb": 128}
        )
        assert result.ok is False
        assert len(result.errors) == 2
        for error in result.errors:
            assert "must carry the wal_size unit 'mb'" in error

    def test_unknown_capacity_key_is_rejected(self) -> None:
        result = self.validator.validate(
            {"cpu_load_warning_percent": 80, "cpu_load_critical_percent": 90}
        )
        assert result.ok is False
        assert len(result.errors) == 2
        for error in result.errors:
            assert "names an unknown metric" in error
            assert "cpu_load" in error

    def test_non_numeric_capacity_value_is_rejected(self) -> None:
        result = self.validator.validate({"db_size_critical_mb": True})
        assert result.ok is False
        assert len(result.errors) == 1
        assert "must be a number" in result.errors[0]

    def test_value_differing_from_the_owner_is_rejected(self) -> None:
        result = self.validator.validate(
            {"db_size_warning_mb": 64},
            {"db_size_warning_mb": 128},
        )
        assert result.ok is False
        assert len(result.errors) == 1
        assert "differs from the owner value" in result.errors[0]

    def test_value_equal_to_the_owner_is_accepted(self) -> None:
        result = self.validator.validate(
            {"wal_size_critical_mb": 128},
            {"wal_size_critical_mb": 128},
        )
        assert result.ok is True

    def test_owner_comparison_without_the_owner_mapping_reports_nothing(self) -> None:
        result = self.validator.validate({"db_size_warning_mb": 64})
        assert result.ok is True

    def test_partial_pair_is_not_direction_checked(self) -> None:
        # A one-sided pair cannot contradict the direction, so only the key shape is checked.
        result = self.validator.validate({"db_size_warning_mb": 256})
        assert result.ok is True


class TestNumericRanges:
    """Startup range validation of the numeric RAG keys (ragrem001 REQ-003)."""

    INT_MINIMUMS = {
        "embed_retry": 1,
        "embed_workers": 1,
        "top_k_search": 1,
        "top_k_rerank": 1,
        "rag_top_k": 1,
        "max_chunks_per_doc": 1,
        "mqe_n_queries": 1,
        "sqlite_busy_timeout_ms": 0,
        "max_depth": 0,
    }

    def setup_method(self) -> None:
        self.validator = RagConfigValidator()

    @pytest.mark.parametrize("key", list(INT_MINIMUMS))
    def test_the_boundary_value_is_accepted(self, key: str) -> None:
        result = self.validator.validate({key: self.INT_MINIMUMS[key]})
        assert result.ok is True

    @pytest.mark.parametrize("key", list(INT_MINIMUMS))
    def test_a_value_below_the_minimum_is_rejected_with_the_key(self, key: str) -> None:
        result = self.validator.validate({key: self.INT_MINIMUMS[key] - 1})
        assert result.ok is False
        assert any(key in error for error in result.errors)

    @pytest.mark.parametrize("key", list(INT_MINIMUMS))
    @pytest.mark.parametrize("bad", [True, "3", 2.5])
    def test_a_non_integer_is_rejected(self, key: str, bad: object) -> None:
        result = self.validator.validate({key: bad})
        assert any(key in error for error in result.errors)

    def test_score_range(self) -> None:
        assert self.validator.validate({"rag_min_score": 0}).ok is True
        assert self.validator.validate({"rag_min_score": 2.0}).ok is True
        for bad in (-0.1, float("nan"), float("inf"), True, "1"):
            result = self.validator.validate({"rag_min_score": bad})
            assert any("rag_min_score" in error for error in result.errors), bad

    def test_absent_keys_pass(self) -> None:
        assert self.validator.validate({}).ok is True

    def test_removed_key_message_has_no_archived_reference(self) -> None:
        result = self.validator.validate({"use_semantic_cache": True})
        assert len(result.errors) == 1
        error = result.errors[0]
        assert "use_semantic_cache" in error
        assert "are no longer supported" in error
        assert "issues/done/" not in error
        assert "was removed" not in error


class TestRemovedDelegationMessageShape:
    """Tests for removed-delegation key message shape (REQ-011)."""

    validator = RagConfigValidator()

    def test_removed_delegation_message_names_mcp_routing_without_history(self) -> None:
        result = self.validator.validate({"rag_auth_token": "secret"})
        assert len(result.errors) >= 1
        error = next(e for e in result.errors if "rag_auth_token" in e)
        assert "rag-pipeline-mcp" in error
        assert "issues/done/" not in error

    def test_removed_keys_produce_one_error_each(self) -> None:
        result = self.validator.validate(
            {"use_semantic_cache": True, "rag_auth_token": "x"}
        )
        assert len(result.errors) == 2


class TestEveryProblemIsReported:
    def test_two_bad_templates_produce_two_errors(self) -> None:
        result = RagConfigValidator().validate(
            {"mqe_prompt_template": 1, "rerank_prompt_template": True}
        )
        assert result.errors == [
            "Configuration key 'mqe_prompt_template' must be a string, got int",
            "Configuration key 'rerank_prompt_template' must be a string, got bool",
        ]

    def test_removed_key_messages_and_order(self) -> None:
        result = RagConfigValidator().validate(
            {"rag_auth_token": "x", "use_semantic_cache": True}
        )
        assert result.errors == [
            "Configuration key(s) use_semantic_cache are no longer supported "
            "-- remove use_semantic_cache from your configuration.",
            "Configuration key(s) rag_auth_token are no longer supported "
            "-- RAG is reached only through rag-pipeline-mcp; "
            "remove rag_auth_token from your configuration.",
        ]
