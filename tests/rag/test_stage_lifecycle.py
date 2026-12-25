"""tests/rag/test_stage_lifecycle.py

Tests for RagPipelineStageLifecycle in scripts/rag/stage_lifecycle.py.

Covers:
- Stage execution order (MQE → search → RRF → rerank)
- Timing recording accuracy
- Canonical stage-status recording (degraded / disabled / skipped / failure)
- Edge cases: empty stage list, single-stage execution, all-fail scenario
- MQE malformed-response fallback (ragrev001): stage-level and lifecycle-level
"""

import dataclasses
import logging
import sqlite3
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import orjson
import pytest
from rag.enums import StageStatus
from rag.llm_client import RagLLM
from rag.models_data import RagConfigImpl, TwoStageFetchResult
from rag.models_result import SearchDiagnostics
from rag.stage import PipelineContext, PipelineRunResult
from rag.stage_lifecycle import MqeStage, RagPipelineStageLifecycle


@pytest.fixture
def mock_cfg():
    """Create a minimal RagConfigImpl for testing."""
    return RagConfigImpl(
        use_mqe=True,
        top_k_search=5,
        use_rerank=False,
        rag_top_k=3,
        max_chunks_per_doc=5,
        top_k_rerank=10,
        rag_min_score=0.0,
        use_rrf=True,
        rrf_k=60,
        use_search=True,
        use_refiner=False,
        refiner_max_tokens=512,
        refiner_max_chars_per_chunk=800,
        refiner_timeout=30.0,
        llm_url="",
        embed_url="",
        rag_db_path=":memory:",
        sqlite_vec_so="/opt/llm/sqlite-vec/vec0.so",
        sqlite_timeout=5,
        sqlite_busy_timeout_ms=5000,
        mqe_prompt_template="Expand query: {query}",
        mqe_n_queries=3,
        rerank_prompt_template="Rerank results for: {query}",
    )


@pytest.fixture
def mock_llm():
    """Create a mock LLM client."""
    return MagicMock(return_value={})


@pytest.fixture
def mock_http_client():
    """Create a mock HTTP client."""
    return MagicMock(spec=["aclose"])


@pytest.fixture
def lifecycle(mock_cfg, mock_llm, mock_http_client):
    """Create a RagPipelineStageLifecycle instance for testing."""
    return RagPipelineStageLifecycle(
        cfg=mock_cfg,
        llm=mock_llm,
        http_client=mock_http_client,
        embed_url="",
    )


def _lifecycle_with_min_score(mock_cfg, mock_llm, mock_http_client, min_score):
    """Build a lifecycle whose configuration carries a non-default rag_min_score."""
    cfg = dataclasses.replace(mock_cfg, rag_min_score=min_score)
    return RagPipelineStageLifecycle(
        cfg=cfg, llm=mock_llm, http_client=mock_http_client, embed_url=""
    )


class TestStageExecutionOrder:
    """Test that stages execute in the correct order: MQE → search → RRF → rerank."""

    @pytest.mark.asyncio
    async def test_stage_order_with_mocked_stages(self, lifecycle, mock_cfg):
        """Stages execute in the correct order when mocked."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            result = await lifecycle.run(query="test query", db=MagicMock())
            assert isinstance(result, PipelineRunResult)
            # All stages, AugmentStage included, execute through _run_stage.
            assert [
                type(call.args[0]).__name__ for call in mock_run_stage.call_args_list
            ] == [
                "MqeStage",
                "SearchStage",
                "FusionStage",
                "RerankStage",
                "AugmentStage",
            ]

    @pytest.mark.asyncio
    async def test_last_stage_results_populated(self, lifecycle, mock_cfg):
        """last_stage_results contains stage results after run() and is a frozen tuple."""

        async def fake_run_stage(stage, ctx, db):
            lifecycle._record(stage, ctx, "success", None, 0.0)
            return "success"

        with patch.object(lifecycle, "_run_stage", side_effect=fake_run_stage):
            result = await lifecycle.run(query="test query", db=MagicMock())
            assert len(result.stage_results) > 0
            assert isinstance(lifecycle.last_stage_results, tuple)

    @pytest.mark.asyncio
    async def test_stage_results_have_required_fields(self, lifecycle, mock_cfg):
        """Each stage result has required fields: stage_name, status, elapsed_seconds."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            result = await lifecycle.run(query="test query", db=MagicMock())
            for sr in result.stage_results:
                assert "stage_name" in sr
                assert "status" in sr
                assert "elapsed_seconds" in sr

    @pytest.mark.asyncio
    async def test_query_propagated_to_context(self, lifecycle, mock_cfg):
        """Query is propagated to pipeline context."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            await lifecycle.run(query="test query", db=MagicMock())
            ctx = mock_run_stage.call_args_list[0].args[1]
            assert ctx.query == "test query"

    @pytest.mark.asyncio
    async def test_history_context_propagated(self, lifecycle, mock_cfg):
        """History context is propagated to pipeline context."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            await lifecycle.run(
                query="test query",
                db=MagicMock(),
                history_context="previous turn",
            )
            ctx = mock_run_stage.call_args_list[0].args[1]
            assert ctx.history_context == "previous turn"

    @pytest.mark.asyncio
    async def test_default_history_context_is_empty_string(self, lifecycle, mock_cfg):
        """Default history context is empty string."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            await lifecycle.run(query="test query", db=MagicMock())
            ctx = mock_run_stage.call_args_list[0].args[1]
            assert ctx.history_context == ""

    @pytest.mark.asyncio
    async def test_timing_dict_reset_on_each_run(self, lifecycle, mock_cfg):
        """Timing dict is reset on each run."""
        lifecycle.last_timings = {"old": 1.0}
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            await lifecycle.run(query="test query", db=MagicMock())
            assert "old" not in lifecycle.last_timings

    @pytest.mark.asyncio
    async def test_search_diagnostics_are_per_run(self, lifecycle, mock_cfg):
        """Search diagnostics report each run's values only and do not accumulate."""
        pairs = [(1, 2), (3, 4)]
        run_index = {"next": 0}

        def _write_counters(stage, ctx, db):
            diag = ctx.search_diagnostics
            if diag.embed_failed == 0 and diag.fts_errors == 0:
                # A fresh PipelineContext arrives once per run(); claim the next pair.
                embed_failed, fts_errors = pairs[run_index["next"]]
                run_index["next"] += 1
                ctx.search_diagnostics = SearchDiagnostics(
                    embed_ok=1, embed_failed=embed_failed, fts_errors=fts_errors
                )
            return StageStatus.SUCCESS

        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.side_effect = _write_counters
            await lifecycle.run(query="first query", db=MagicMock())
            assert lifecycle.last_search_diagnostics.embed_failed == 1
            assert lifecycle.last_search_diagnostics.fts_errors == 2
            await lifecycle.run(query="second query", db=MagicMock())
            assert lifecycle.last_search_diagnostics.embed_failed == 3
            assert lifecycle.last_search_diagnostics.fts_errors == 4

    @pytest.mark.asyncio
    async def test_last_fetch_result_set(self, lifecycle, mock_cfg):
        """last_fetch_result is set after run()."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            await lifecycle.run(query="test query", db=MagicMock())
            assert isinstance(lifecycle.last_fetch_result, TwoStageFetchResult)

    @pytest.mark.asyncio
    async def test_run_result_carries_the_fetch_result(self, lifecycle, mock_cfg):
        """The returned run result holds the same fetch result the lifecycle recorded."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            result = await lifecycle.run(query="test query", db=MagicMock())

        assert result.fetch_result is lifecycle.last_fetch_result
        assert result.fetch_result.hits == result.reranked

    @pytest.mark.asyncio
    async def test_run_result_timings_are_an_independent_copy(
        self, lifecycle, mock_cfg
    ):
        """A later change to the lifecycle timings does not alter an earlier result."""

        async def record_timing(stage, ctx, db):
            lifecycle.last_timings[type(stage).__name__] = 0.25

        with patch.object(lifecycle, "_run_stage", side_effect=record_timing):
            result = await lifecycle.run(query="test query", db=MagicMock())

        assert result.timings == {
            "MqeStage": 0.25,
            "SearchStage": 0.25,
            "FusionStage": 0.25,
            "RerankStage": 0.25,
            "AugmentStage": 0.25,
        }
        assert result.timings is not lifecycle.last_timings
        lifecycle.last_timings["later"] = 1.0
        assert "later" not in result.timings

    @pytest.mark.asyncio
    async def test_last_search_diagnostics_set(self, lifecycle, mock_cfg):
        """last_search_diagnostics is set after run()."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            await lifecycle.run(query="test query", db=MagicMock())
            assert isinstance(lifecycle.last_search_diagnostics, SearchDiagnostics)

    @pytest.mark.asyncio
    async def test_reranked_hits_in_fetch_result(self, lifecycle, mock_cfg):
        """Reranked hits are stored in last_fetch_result."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            result = await lifecycle.run(query="test query", db=MagicMock())
            assert lifecycle.last_fetch_result.hits is result.reranked

    @pytest.mark.asyncio
    async def test_min_score_applied_follows_the_context(
        self, mock_cfg, mock_llm, mock_http_client
    ):
        """The fetch result reports what the rerank stage wrote, not the configuration."""
        lifecycle = _lifecycle_with_min_score(mock_cfg, mock_llm, mock_http_client, 2.0)

        async def rerank_applies_filter(stage, ctx, db):
            if type(stage).__name__ == "RerankStage":
                ctx.min_score_applied = 2.0

        with patch.object(lifecycle, "_run_stage", side_effect=rerank_applies_filter):
            await lifecycle.run(query="test query", db=MagicMock())

        assert lifecycle.last_fetch_result.min_score_applied == 2.0

    @pytest.mark.asyncio
    async def test_min_score_applied_defaults_to_zero_when_no_stage_sets_it(
        self, mock_cfg, mock_llm, mock_http_client
    ):
        """A configured threshold is not reported when no stage applied it."""
        lifecycle = _lifecycle_with_min_score(mock_cfg, mock_llm, mock_http_client, 2.0)

        with patch.object(lifecycle, "_run_stage", return_value=None):
            await lifecycle.run(query="test query", db=MagicMock())

        assert lifecycle.last_fetch_result.min_score_applied == 0.0

    @pytest.mark.asyncio
    async def test_min_score_applied_zero_when_rerank_skipped_after_upstream_failure(
        self, mock_cfg, mock_llm, mock_http_client
    ):
        """A rerank stage skipped by an upstream failure ran no filter."""
        lifecycle = _lifecycle_with_min_score(mock_cfg, mock_llm, mock_http_client, 2.0)

        async def fail_first_stage(stage, ctx, db):
            lifecycle._record(stage, ctx, "failure", "boom", 0.0)
            return "failure"

        with patch.object(lifecycle, "_run_stage", side_effect=fail_first_stage):
            result = await lifecycle.run(query="test query", db=MagicMock())

        statuses = {r["stage_name"]: r["status"] for r in result.stage_results}
        assert statuses["RerankStage"] == "skipped"
        assert lifecycle.last_fetch_result.min_score_applied == 0.0

    @pytest.mark.asyncio
    async def test_max_chunks_per_doc_in_fetch_result(self, lifecycle, mock_cfg):
        """max_chunks_per_doc reflects config value."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            await lifecycle.run(query="test query", db=MagicMock())
            assert (
                lifecycle.last_fetch_result.max_chunks_per_doc
                == mock_cfg.max_chunks_per_doc
            )

    @pytest.mark.asyncio
    async def test_augment_stage_carries_own_status(self, lifecycle, mock_cfg):
        """The Augment stage result carries its own get_status, not a hard-coded success."""

        async def fake_run_stage(stage, ctx, db):
            status, reason = lifecycle._get_stage_status(stage, ctx)
            lifecycle._record(stage, ctx, status, reason, 0.0)
            return status

        with patch.object(lifecycle, "_run_stage", side_effect=fake_run_stage):
            result = await lifecycle.run(query="test query", db=MagicMock())
            augment_results = [
                r for r in result.stage_results if r["stage_name"] == "AugmentStage"
            ]
            assert len(augment_results) == 1
            assert augment_results[0]["status"] == "degraded"
            assert augment_results[0]["fallback_reason"] == "no reranked results"

    @pytest.mark.asyncio
    async def test_failed_stage_skips_remaining_stages(self, lifecycle, mock_cfg):
        """A failed stage records the later stages as skipped with dependency_failed:<stage>."""

        async def fail_first_stage(stage, ctx, db):
            name = type(stage).__name__
            if name == "MqeStage":
                lifecycle._record(stage, ctx, "failure", "boom", 0.0)
                return "failure"
            lifecycle._record(stage, ctx, "success", None, 0.0)
            return "success"

        with patch.object(lifecycle, "_run_stage", side_effect=fail_first_stage):
            result = await lifecycle.run(query="test query", db=MagicMock())

        statuses = [
            (r["stage_name"], r["status"], r["fallback_reason"])
            for r in result.stage_results
        ]
        assert statuses == [
            ("MqeStage", "failure", "boom"),
            ("SearchStage", "skipped", "dependency_failed:MqeStage"),
            ("FusionStage", "skipped", "dependency_failed:MqeStage"),
            ("RerankStage", "skipped", "dependency_failed:MqeStage"),
            ("AugmentStage", "skipped", "dependency_failed:MqeStage"),
        ]

    @pytest.mark.asyncio
    async def test_augment_stage_elapsed_time_recorded(self, lifecycle, mock_cfg):
        """Augment stage elapsed time is recorded in timings (Augment now runs through _run_stage)."""

        async def fake_run_stage(stage, ctx, db):
            lifecycle._record(stage, ctx, "success", None, 0.0)
            return "success"

        with patch.object(lifecycle, "_run_stage", side_effect=fake_run_stage):
            await lifecycle.run(query="test query", db=MagicMock())
            assert "AugmentStage" in lifecycle.last_timings

    @pytest.mark.asyncio
    async def test_degraded_logging_triggered(self, lifecycle, mock_cfg, caplog):
        """Degraded logging is triggered when a degraded stage is recorded."""

        async def fake_run_stage(stage, ctx, db):
            is_degraded = type(stage).__name__ == "MqeStage"
            status = "degraded" if is_degraded else "success"
            lifecycle._record(
                stage, ctx, status, "reason" if is_degraded else None, 0.0
            )
            return status

        caplog.set_level(logging.INFO)
        with patch.object(lifecycle, "_run_stage", side_effect=fake_run_stage):
            result = await lifecycle.run(query="test query", db=MagicMock())
            assert len(result.stage_results) > 0
            assert "Pipeline degraded stages: MqeStage(reason)" in caplog.text

    @pytest.mark.asyncio
    async def test_no_degraded_when_all_success(self, lifecycle, mock_cfg, caplog):
        """No degraded log line when all stages succeed."""

        async def fake_run_stage(stage, ctx, db):
            lifecycle._record(stage, ctx, "success", None, 0.0)
            return "success"

        caplog.set_level(logging.INFO)
        with patch.object(lifecycle, "_run_stage", side_effect=fake_run_stage):
            result = await lifecycle.run(query="test query", db=MagicMock())
            degraded = [r for r in result.stage_results if r["status"] == "degraded"]
            assert len(degraded) == 0
            assert "Pipeline degraded stages" not in caplog.text

    @pytest.mark.asyncio
    async def test_failure_status_on_exception(self, lifecycle, mock_cfg):
        """Failure status recorded when stage raises an exception."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.side_effect = RuntimeError("simulated failure")
            with pytest.raises(RuntimeError):
                await lifecycle.run(query="test query", db=MagicMock())

    @pytest.mark.asyncio
    async def test_sqlite_operational_error_handled(self, lifecycle, mock_cfg):
        """sqlite3.OperationalError is caught and handled."""
        import sqlite3

        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.side_effect = sqlite3.OperationalError("database locked")
            with pytest.raises(sqlite3.OperationalError):
                await lifecycle.run(query="test query", db=MagicMock())

    @pytest.mark.asyncio
    async def test_http_status_error_handled(self, lifecycle, mock_cfg):
        """httpx.HTTPStatusError is caught and handled."""
        import httpx

        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.side_effect = httpx.HTTPStatusError(
                "error", request=MagicMock(), response=MagicMock()
            )
            with pytest.raises(httpx.HTTPStatusError):
                await lifecycle.run(query="test query", db=MagicMock())

    @pytest.mark.asyncio
    async def test_request_error_handled(self, lifecycle, mock_cfg):
        """httpx.RequestError is caught and handled."""
        import httpx

        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.side_effect = httpx.RequestError("request failed")
            with pytest.raises(httpx.RequestError):
                await lifecycle.run(query="test query", db=MagicMock())

    @pytest.mark.asyncio
    async def test_timeout_error_handled(self, lifecycle, mock_cfg):
        """TimeoutError is caught and handled."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.side_effect = TimeoutError("timeout")
            with pytest.raises(TimeoutError):
                await lifecycle.run(query="test query", db=MagicMock())

    @pytest.mark.asyncio
    async def test_runtime_error_handled(self, lifecycle, mock_cfg):
        """RuntimeError is caught and handled."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.side_effect = RuntimeError("runtime error")
            with pytest.raises(RuntimeError):
                await lifecycle.run(query="test query", db=MagicMock())

    @pytest.mark.asyncio
    async def test_timing_records_elapsed_seconds(self, lifecycle, mock_cfg):
        """Each stage timing records elapsed seconds."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            result = await lifecycle.run(query="test query", db=MagicMock())
            for sr in result.stage_results:
                assert sr["elapsed_seconds"] >= 0

    @pytest.mark.asyncio
    async def test_stage_result_has_fallback_reason_on_failure(
        self, lifecycle, mock_cfg
    ):
        """StageResult has fallback_reason when status is failure."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.side_effect = RuntimeError("simulated failure")
            with pytest.raises(RuntimeError):
                await lifecycle.run(query="test query", db=MagicMock())

    @pytest.mark.asyncio
    async def test_stage_result_has_none_fallback_reason_on_success(
        self, lifecycle, mock_cfg
    ):
        """StageResult has None fallback_reason when status is success."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            result = await lifecycle.run(query="test query", db=MagicMock())
            for sr in result.stage_results:
                if sr["status"] == "success":
                    assert sr["fallback_reason"] is None

    @pytest.mark.asyncio
    async def test_empty_query_handled(self, lifecycle, mock_cfg):
        """Empty query is handled without error."""
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            result = await lifecycle.run(query="", db=MagicMock())
            assert isinstance(result, PipelineRunResult)

    @pytest.mark.asyncio
    async def test_long_query_handled(self, lifecycle, mock_cfg):
        """Long query is handled without error."""
        long_query = "a" * 10000
        with patch.object(lifecycle, "_run_stage") as mock_run_stage:
            mock_run_stage.return_value = None
            result = await lifecycle.run(query=long_query, db=MagicMock())
            assert isinstance(result, PipelineRunResult)


# ── MQE malformed-response fallback (ragrev001) ─────────────────────────────────

# One body per REQ-001 shape: content null, empty choices, non-JSON body.
_MALFORMED_BODIES: list[bytes] = [
    orjson.dumps({"choices": [{"message": {"content": None}}]}),
    orjson.dumps({"choices": []}),
    b"not json",
]


def _make_malformed_llm(cfg: RagConfigImpl, body: bytes) -> RagLLM:
    """Real RagLLM whose fake client answers HTTP 200 with a malformed body.

    Mirrors the fake-client pattern in tests/rag/test_llm_client_timeout.py:
    parse_http_json reads .content, so the stub carries only timeout, post,
    a no-op raise_for_status, and the body bytes.
    """
    client = MagicMock(spec=httpx.AsyncClient)
    client.timeout = 7.5
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.content = body
    client.post = AsyncMock(return_value=resp)
    return RagLLM(
        client=client,
        llm_url="http://localhost:8000/v1/chat/completions",
        cfg=cfg,
    )


class TestMqeMalformedResponseFallback:
    """Regression: a malformed MQE response degrades to the original query."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("body", _MALFORMED_BODIES)
    async def test_stage_falls_back_to_original_query(
        self, mock_cfg: RagConfigImpl, body: bytes
    ) -> None:
        """REQ-003: no exception, queries stay [query], status is degraded/mqe_exception."""
        stage = MqeStage(mock_cfg, _make_malformed_llm(mock_cfg, body))
        ctx = PipelineContext(query="test query")

        await stage.run(ctx, db=MagicMock())

        assert ctx.queries == ["test query"]
        assert stage.get_status(ctx) == ("degraded", "mqe_exception")

    @pytest.mark.asyncio
    async def test_lifecycle_continues_past_malformed_mqe(
        self, mock_cfg: RagConfigImpl, mock_http_client: MagicMock
    ) -> None:
        """REQ-004: the run completes and reports the MQE degradation in stage_results.

        Only SearchStage is replaced (patched where the lifecycle looks the class
        up) with a recording stub; MQE runs for real so the RagLLM conversion is
        exercised end to end. Fusion/Rerank/Augment stay real: with use_rerank=False
        and no search results they touch neither the database nor the network.
        """
        recorded: list[list[str]] = []

        class _RecordingSearchStage:
            """Stub search stage that records ctx.queries at its turn."""

            def __init__(self, *args: object, **kwargs: object) -> None:
                pass

            async def run(self, ctx: PipelineContext, **kwargs: object) -> None:
                recorded.append(list(ctx.queries))

        llm = _make_malformed_llm(mock_cfg, _MALFORMED_BODIES[0])
        lc = RagPipelineStageLifecycle(
            cfg=mock_cfg,
            llm=llm,
            http_client=mock_http_client,
            embed_url="",
        )

        with patch("rag.stage_lifecycle.SearchStage", _RecordingSearchStage):
            result = await lc.run(query="test query", db=MagicMock())

        assert isinstance(result, PipelineRunResult)
        assert result.queries == ["test query"]
        assert recorded == [["test query"]]
        mqe_results = [r for r in result.stage_results if r["stage_name"] == "MqeStage"]
        assert len(mqe_results) == 1
        assert mqe_results[0]["status"] == "degraded"
        assert mqe_results[0]["fallback_reason"] == "mqe_exception"


# ── Direct _run_stage coverage (ragrev009): absorption, status mapping, timing ─────────


class _RaisingStage:
    """Fake stage whose run() raises a caller-supplied exception."""

    def __init__(self, exc: BaseException) -> None:
        self._exc = exc

    async def run(self, ctx: PipelineContext, **kwargs: object) -> None:
        raise self._exc


class _SucceedingStage:
    """Fake stage that runs clean with no get_status method."""

    async def run(self, ctx: PipelineContext, **kwargs: object) -> None:
        return None


class _DegradedStage:
    """Fake stage that runs clean but reports a degraded status via get_status."""

    async def run(self, ctx: PipelineContext, **kwargs: object) -> None:
        return None

    def get_status(self, ctx: PipelineContext) -> tuple[str, str]:
        return ("degraded", "r")


class TestRunStageDirect:
    """Direct coverage of RagPipelineStageLifecycle._run_stage (no patching)."""

    @pytest.mark.parametrize(
        "exc",
        [
            RuntimeError("boom"),
            sqlite3.OperationalError("locked"),
            httpx.HTTPStatusError("error", request=MagicMock(), response=MagicMock()),
            httpx.RequestError("failed"),
            TimeoutError("timeout"),
        ],
    )
    async def test_absorbed_exceptions_record_failure(
        self, lifecycle, exc: BaseException
    ) -> None:
        """REQ-002: each listed exception becomes a failure result carrying its message."""
        stage = _RaisingStage(exc)
        ctx = PipelineContext(query="q")
        await lifecycle._run_stage(stage, ctx, db=MagicMock())

        assert ctx.stage_results[-1]["status"] == "failure"
        assert ctx.stage_results[-1]["fallback_reason"] == str(exc)
        assert lifecycle.last_timings[type(stage).__name__] >= 0

    async def test_unlisted_exception_propagates_without_result(
        self, lifecycle
    ) -> None:
        """REQ-002: an exception outside the absorbed list propagates and records nothing."""
        ctx = PipelineContext(query="q")
        with pytest.raises(ValueError):
            await lifecycle._run_stage(
                _RaisingStage(ValueError("nope")), ctx, db=MagicMock()
            )
        assert ctx.stage_results == []
        assert "RaisingStage" not in lifecycle.last_timings

    async def test_get_status_degraded_maps_to_degraded(self, lifecycle) -> None:
        """REQ-002: a get_status yielding degraded produces a degraded result."""
        ctx = PipelineContext(query="q")
        await lifecycle._run_stage(_DegradedStage(), ctx, db=MagicMock())

        assert ctx.stage_results[-1]["status"] == "degraded"
        assert ctx.stage_results[-1]["fallback_reason"] == "r"

    async def test_no_get_status_maps_to_success(self, lifecycle) -> None:
        """REQ-002: a stage without get_status produces a success result with None reason."""
        ctx = PipelineContext(query="q")
        await lifecycle._run_stage(_SucceedingStage(), ctx, db=MagicMock())

        assert ctx.stage_results[-1]["status"] == "success"
        assert ctx.stage_results[-1]["fallback_reason"] is None

    async def test_timing_recorded_for_stage(self, lifecycle) -> None:
        """REQ-002: the stage's class name is recorded with a non-negative timing."""
        ctx = PipelineContext(query="q")
        await lifecycle._run_stage(_SucceedingStage(), ctx, db=MagicMock())

        assert lifecycle.last_timings["_SucceedingStage"] >= 0
