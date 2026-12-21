"""Tests for tools/run_embed_workers_benchmark.py (REQ-001, REQ-004).

Mocked HTTP only (httpx.MockTransport): no live embed endpoint is contacted, and
every scratch path is under pytest's tmp_path.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import orjson
import pytest
from rag.ingestion.embedding import EmbeddingService
from rag.ingestion.pipeline_utils import read_chunk_json

from tools.run_embed_workers_benchmark import (
    DEFAULT_SEED,
    build_scratch_corpus,
    guard_scratch_paths,
    main,
    measure_one,
    probe_endpoint,
)

pytestmark = pytest.mark.contract

EMBEDDING_DIMS = 1024
CONFIG_BODY = 'embed_url = "http://embed.test:8081"\nembed_retry = 1\n'


def _write_config(tmp_path: Path) -> Path:
    config_path = tmp_path / "config" / "ingester.toml"
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(CONFIG_BODY, encoding="utf-8")
    return config_path


def _mock_client(handler: Any) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def _embed_ok(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"embedding": [0.5] * EMBEDDING_DIMS})


def test_probe_passes_on_the_production_response_shape() -> None:
    """AC-1 basis: a 2xx response with an embedding vector passes the probe."""
    with _mock_client(_embed_ok) as client:
        result = probe_endpoint(client, "http://embed.test:8081/embedding")
    assert result.ok
    assert result.reason == "ok"


def test_probe_passes_on_the_pooled_list_response_shape() -> None:
    """The live endpoint answers [{"index": 0, "embedding": [[...]]}]; it must pass."""

    def handler(request: httpx.Request) -> httpx.Response:
        body = [{"index": 0, "embedding": [[0.5] * EMBEDDING_DIMS]}]
        return httpx.Response(200, json=body)

    with _mock_client(handler) as client:
        result = probe_endpoint(client, "http://embed.test:8081/embedding")
    assert result.ok
    assert result.reason == "ok"


def test_probe_aborts_on_a_list_with_two_objects() -> None:
    """More than one object is not a recognized shape and keeps the named reason."""

    def handler(request: httpx.Request) -> httpx.Response:
        one = {"embedding": [0.5] * EMBEDDING_DIMS}
        return httpx.Response(200, json=[one, one])

    with _mock_client(handler) as client:
        result = probe_endpoint(client, "http://embed.test:8081/embedding")
    assert not result.ok
    assert "malformed" in result.reason


def test_probe_aborts_on_connect_failure() -> None:
    """AC-3 basis: a connect failure names the reason 'endpoint unreachable'."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    with _mock_client(handler) as client:
        result = probe_endpoint(client, "http://embed.test:8081/embedding")
    assert not result.ok
    assert result.reason.startswith("endpoint unreachable")


def test_probe_aborts_on_501_and_names_the_status() -> None:
    """The 2026-12-20 blocker (embeddings started without --embeddings) is named."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            501,
            json={
                "error": {
                    "code": 501,
                    "message": "This server does not support embeddings. Start it with `--embeddings`",
                }
            },
        )

    with _mock_client(handler) as client:
        result = probe_endpoint(client, "http://embed.test:8081/embedding")
    assert not result.ok
    assert "501" in result.reason
    assert "does not support embeddings" in result.reason


def test_probe_aborts_on_a_malformed_response_payload() -> None:
    """A 2xx body without an 'embedding' list is a probe abort, not a measurement."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": []})

    with _mock_client(handler) as client:
        result = probe_endpoint(client, "http://embed.test:8081/embedding")
    assert not result.ok
    assert "malformed" in result.reason


def test_main_aborts_with_exit_1_before_generating_any_corpus(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """REQ-001: a failed probe ends the run non-zero and writes no corpus or record."""
    config_path = _write_config(tmp_path)
    corpus_dir = tmp_path / "corpus"
    record_path = tmp_path / "record.json"

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(501, json={"error": {"message": "not supported"}})

    with _mock_client(handler) as client:
        code = main(
            [
                "--config",
                str(config_path),
                "--corpus-dir",
                str(corpus_dir),
                "--record",
                str(record_path),
                "--corpus-size",
                "3",
            ],
            http_client=client,
        )
    assert code == 1
    assert "probe abort" in capsys.readouterr().err
    assert not corpus_dir.exists()
    assert not record_path.exists()


def test_scratch_guard_rejects_paths_under_the_production_root() -> None:
    """REQ-001: /opt/llm is rejected by the guard function itself."""
    offending = guard_scratch_paths(
        [Path("/opt/llm/rag_src/chunk"), Path("/opt/llm/bench_record.json")]
    )
    assert len(offending) == 2
    assert guard_scratch_paths([Path("/tmp/opencode/corpus")]) == []


def test_main_rejects_production_scratch_paths_with_exit_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """REQ-001: the CLI refuses production-root paths before touching the endpoint."""
    config_path = _write_config(tmp_path)

    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("the guard must abort before the probe")

    with _mock_client(handler) as client:
        code = main(
            [
                "--config",
                str(config_path),
                "--corpus-dir",
                "/opt/llm/rag_src/chunk",
                "--record",
                str(tmp_path / "record.json"),
            ],
            http_client=client,
        )
    assert code == 2
    assert "/opt/llm" in capsys.readouterr().err


def test_record_holds_per_count_rows_and_the_corpus_passes_the_strict_reader(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """REQ-004: per-count wall time, failure counts, endpoint, and date are recorded."""
    config_path = _write_config(tmp_path)
    corpus_dir = tmp_path / "corpus"
    record_path = tmp_path / "record.json"

    with _mock_client(_embed_ok) as client:
        code = main(
            [
                "--config",
                str(config_path),
                "--workers",
                "1,2",
                "--corpus-size",
                "3",
                "--seed",
                str(DEFAULT_SEED),
                "--corpus-dir",
                str(corpus_dir),
                "--record",
                str(record_path),
            ],
            http_client=client,
        )
    assert code == 0
    record = orjson.loads(record_path.read_bytes())
    assert record["endpoint"] == "http://embed.test:8081/embedding"
    assert record["workers_tested"] == [1, 2]
    assert record["corpus_size"] == 3
    assert record["seed"] == DEFAULT_SEED
    assert record["probe"]["ok"] is True
    assert len(record["results"]) == 2
    for row in record["results"]:
        assert row["prepared_count"] == 3
        assert row["embed_failed_count"] == 0
        assert row["other_failed_count"] == 0
        assert row["wall_time_s"] >= 0.0
        assert row["endpoint"] == "http://embed.test:8081/embedding"
        assert row["date"]
    stdout = capsys.readouterr().out
    for workers in (1, 2):
        assert f"workers={workers}" in stdout


def test_seeded_corpus_is_deterministic_and_passes_read_chunk_json(
    tmp_path: Path,
) -> None:
    """REQ-001: the seeded corpus is reproducible and accepted by read_chunk_json."""
    first = build_scratch_corpus(tmp_path / "a", 4, DEFAULT_SEED)
    second = build_scratch_corpus(tmp_path / "b", 4, DEFAULT_SEED)
    assert [p.read_bytes() for p in first] == [p.read_bytes() for p in second]
    for path in first:
        document = read_chunk_json(path)
        assert document.content.strip()
        assert document.chunk_type == "text"
    changed = build_scratch_corpus(tmp_path / "c", 4, DEFAULT_SEED + 1)
    assert [p.read_bytes() for p in changed] != [p.read_bytes() for p in first]


def test_measure_one_counts_embed_failures_separately(tmp_path: Path) -> None:
    """REQ-004: embed failures land in embed_failed_count, not other_failed_count."""
    paths = build_scratch_corpus(tmp_path / "corpus", 3, DEFAULT_SEED)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": {"message": "upstream failure"}})

    with _mock_client(handler) as client:
        service = EmbeddingService("http://embed.test:8081/embedding", 1, client)
        row = measure_one(service, paths, 2)
    assert row["prepared_count"] == 0
    assert row["embed_failed_count"] == 3
    assert row["other_failed_count"] == 0
