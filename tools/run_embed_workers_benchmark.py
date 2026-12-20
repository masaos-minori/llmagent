#!/usr/bin/env python3
"""tools/run_embed_workers_benchmark.py

Scratch-only benchmark for the embedding worker count (REQ-001, REQ-004 of
plans/20261219-162036_embedw001_benchmark-embedding-worker-count.md; issue
issues/20261219-110332_embedw001_benchmark-embedding-worker-count.md).

The tool probes the embed endpoint the ingester actually uses
(``build_embed_url(cfg["embed_url"])``, the composition applied by
``scripts/rag/ingestion/ingester.py``), aborts on any probe failure, generates a
deterministic scratch corpus of chunk JSON files, and measures one sequential
``ChunkFactory.prepare`` pass per worker count through the unchanged production
objects ``EmbeddingService`` and ``ChunkFactory``. The measured rows are written
as a JSON record. The tool never reads ``rag_db_path`` and never opens a SQLite
file; every writable path is guarded against the production root /opt/llm.

The live measurement run is Plan Phase 2 and stays gated on the embed-llm
``--embeddings`` blocker: a failed probe ends the run, and no simulated or
canned measurement is produced.

Exit codes: 0 success, 1 probe abort, 2 scratch-guard rejection (or usage error).
"""

from __future__ import annotations

import argparse
import random
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import orjson

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from rag.ingestion.embedding import ChunkFactory, EmbeddingService  # noqa: E402
from shared.config_loader import ConfigLoader  # noqa: E402
from shared.llm_client import build_embed_url  # noqa: E402

PRODUCTION_ROOT = Path("/opt/llm")
SCRATCH_ROOT = Path("/tmp/opencode")  # nosec B108 — fixed repository scratch root, not a world-writable temp file; the scratch guard rejects /opt/llm paths
DEFAULT_CONFIG_PATH = REPO_ROOT / "config" / "ingester.toml"
DEFAULT_RECORD_PATH = SCRATCH_ROOT / "embed_workers_benchmark_record.json"
DEFAULT_SEED = 20261219
DEFAULT_CORPUS_SIZE = 200
DEFAULT_WORKERS = "1,4,8"
# The probe stays short; measurement matches the ingester's 60 s client timeout.
PROBE_TIMEOUT = httpx.Timeout(10.0, connect=5.0)
MEASURE_TIMEOUT = httpx.Timeout(60.0, connect=5.0)
PROBE_CONTENT = "benchmark probe"
# prepare() takes a doc_id only for log context; the tool touches no store.
BENCH_DOC_ID = 0

_SENTENCE_POOL: tuple[str, ...] = (
    "The ingestion pipeline writes chunk artifacts before embedding them.",
    "Worker count changes how many embedding requests run at the same time.",
    "A benchmark must measure the same request shape the ingester sends.",
    "Retries apply per request, so a failing endpoint multiplies the wall time.",
    "Scratch corpora keep the measurement away from the production store.",
    "Thread pool sizing is owned by the chunk preparation stage alone.",
    "Deterministic content keeps two runs of the same seed comparable.",
    "Embedding failures are counted separately from parse failures.",
    "The endpoint reports unsupported embeddings with a named error.",
    "Wall time is recorded per worker count in sequential passes.",
    "Chunk files carry an envelope the strict reader validates.",
    "A probe that fails stops the run before any corpus is generated.",
)


@dataclass(frozen=True)
class ProbeResult:
    """Outcome of the endpoint probe: whether it passed and the named reason."""

    ok: bool
    reason: str


def _parse_workers(value: str) -> list[int]:
    """Parse a comma-separated worker-count list; raise argparse.ArgumentError otherwise."""
    counts: list[int] = []
    for token in value.split(","):
        token = token.strip()
        if not token:
            raise argparse.ArgumentError(None, f"--workers: empty entry in {value!r}")
        try:
            count = int(token)
        except ValueError as exc:
            raise argparse.ArgumentError(
                None, f"--workers: {token!r} is not an integer"
            ) from exc
        if count < 1:
            raise argparse.ArgumentError(
                None, f"--workers: {count} must be >= 1 (config_validator minimum)"
            )
        counts.append(count)
    if not counts:
        raise argparse.ArgumentError(None, "--workers: no worker counts given")
    return counts


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    """Parse CLI arguments; worker counts are validated through argparse."""
    parser = argparse.ArgumentParser(
        description="Scratch-only embedding worker-count benchmark (probe first)."
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG_PATH),
        help="path to the ingester config file (default: config/ingester.toml)",
    )
    parser.add_argument(
        "--workers",
        type=_parse_workers,
        default=DEFAULT_WORKERS,
        help=f"comma-separated worker counts (default: {DEFAULT_WORKERS})",
    )
    parser.add_argument(
        "--corpus-size",
        type=int,
        default=DEFAULT_CORPUS_SIZE,
        help=f"number of scratch chunk files (default: {DEFAULT_CORPUS_SIZE})",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help=f"corpus seed (default: {DEFAULT_SEED})",
    )
    parser.add_argument(
        "--corpus-dir",
        default="",
        help="scratch corpus directory (default: a fresh mkdtemp under /tmp/opencode)",
    )
    parser.add_argument(
        "--record",
        default=str(DEFAULT_RECORD_PATH),
        help=f"JSON record path (default: {DEFAULT_RECORD_PATH})",
    )
    return parser.parse_args(argv)


def guard_scratch_paths(paths: list[Path]) -> list[Path]:
    """Return the resolved paths that lie inside the production root /opt/llm."""
    offending: list[Path] = []
    for path in paths:
        resolved = path.resolve()
        if resolved == PRODUCTION_ROOT or PRODUCTION_ROOT in resolved.parents:
            offending.append(resolved)
    return offending


def load_embed_settings(config_path: Path) -> tuple[str, int]:
    """Read only ``embed_url`` and ``embed_retry``; never read ``rag_db_path``.

    Returns the composed endpoint (the URL ``scripts/rag/ingestion/ingester.py``
    posts to) and the retry count.
    """
    cfg = ConfigLoader(config_dir=config_path.parent).load(config_path.name)
    return build_embed_url(str(cfg["embed_url"])), int(cfg["embed_retry"])


def _error_detail(response: httpx.Response) -> str:
    """Return a short, quoted error message from a non-2xx response body, if any."""
    try:
        payload = orjson.loads(response.content)
    except orjson.JSONDecodeError:
        return ""
    if not isinstance(payload, dict):
        return ""
    error = payload.get("error")
    message = error.get("message") if isinstance(error, dict) else error
    if not isinstance(message, str) or not message.strip():
        return ""
    return f", {message.strip()[:120]}"


def probe_endpoint(client: httpx.Client, endpoint: str) -> ProbeResult:
    """POST the production request shape once; return a named-reason ProbeResult.

    The probe targets the embed endpoint itself, not the health endpoint: the
    health endpoint answers ok while embeddings answer 501.
    """
    if not endpoint:
        return ProbeResult(False, "endpoint unresolved: embed_url is empty")
    try:
        response = client.post(endpoint, json={"content": PROBE_CONTENT})
        response.raise_for_status()
    except httpx.RequestError as exc:
        return ProbeResult(False, f"endpoint unreachable: {exc}")
    except httpx.HTTPStatusError as exc:
        detail = _error_detail(exc.response)
        return ProbeResult(
            False,
            f"embeddings not supported (HTTP {exc.response.status_code}{detail})",
        )
    try:
        payload = orjson.loads(response.content)
    except orjson.JSONDecodeError:
        return ProbeResult(False, "probe response malformed: body is not JSON")
    embedding = payload.get("embedding") if isinstance(payload, dict) else None
    if not isinstance(embedding, list) or not embedding:
        return ProbeResult(
            False, "probe response malformed: missing or empty 'embedding' field"
        )
    return ProbeResult(True, "ok")


def _chunk_payload(
    rng: random.Random, index: int, generation_id: str
) -> dict[str, Any]:
    """Build one chunk payload whose key set is exactly the accepted read_chunk_json set."""
    sentence_count = rng.randint(8, len(_SENTENCE_POOL))
    content = " ".join(rng.sample(_SENTENCE_POOL, k=sentence_count))
    return {
        "url": f"https://example.com/benchmark/{index}",
        "content": content,
        "title": f"benchmark chunk {index}",
        "lang": "en",
        "code_blocks": [],
        "etag": None,
        "last_modified": None,
        "normalized_content": content,
        "chunk_index": index,
        "source_file": f"bench-{index:04d}.html",
        "chunk_type": "text",
        "chunking_strategy": "benchmark",
        "fetched_at": "2026-12-20T00:00:00+00:00",
        "schema_version": "1",
        "artifact_type": "chunk",
        "created_by": "chunk_splitter",
        "generation_id": generation_id,
    }


def build_scratch_corpus(corpus_dir: Path, corpus_size: int, seed: int) -> list[Path]:
    """Write ``corpus_size`` deterministic chunk JSON files; return their paths."""
    rng = random.Random(seed)  # nosec B311 — corpus determinism under a fixed seed, not a security context
    generation_id = "".join(rng.choice("0123456789abcdef") for _ in range(16))
    corpus_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for index in range(corpus_size):
        payload = _chunk_payload(rng, index, generation_id)
        path = corpus_dir / f"bench-{index:04d}.json"
        path.write_bytes(orjson.dumps(payload, option=orjson.OPT_INDENT_2))
        paths.append(path)
    return paths


def measure_one(
    service: EmbeddingService, chunk_files: list[Path], workers: int
) -> dict[str, Any]:
    """Run one sequential ``ChunkFactory.prepare`` pass and return its measured row."""
    # Fresh factory per worker count: a new ThreadPoolExecutor sizing, no shared pool.
    factory = ChunkFactory(service, workers)
    started = time.monotonic()
    _, prepared_paths, failed_paths, embed_failed = factory.prepare(
        BENCH_DOC_ID, chunk_files
    )
    wall_time_s = time.monotonic() - started
    return {
        "workers": workers,
        "wall_time_s": round(wall_time_s, 3),
        "prepared_count": len(prepared_paths),
        "embed_failed_count": embed_failed,
        "other_failed_count": len(failed_paths) - embed_failed,
    }


def write_record(record_path: Path, record: dict[str, Any]) -> None:
    """Write the JSON record; the caller has already guarded the path."""
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_bytes(orjson.dumps(record, option=orjson.OPT_INDENT_2))


def _print_summary(record: dict[str, Any]) -> None:
    """Print a human-readable per-count summary to stdout."""
    print(f"endpoint: {record['endpoint']}")
    print(f"corpus_dir rows: corpus_size={record['corpus_size']} seed={record['seed']}")
    for row in record["results"]:
        print(
            f"workers={row['workers']} wall_time_s={row['wall_time_s']:.3f} "
            f"prepared={row['prepared_count']} embed_failed={row['embed_failed_count']} "
            f"other_failed={row['other_failed_count']}"
        )


def main(
    argv: list[str] | None = None, *, http_client: httpx.Client | None = None
) -> int:
    """Run the benchmark; return 0 only on a fully successful measured run."""
    args = _parse_args(argv)
    worker_counts: list[int] = (
        args.workers if isinstance(args.workers, list) else _parse_workers(args.workers)
    )
    if args.corpus_size < 1:
        print("error: --corpus-size must be >= 1", file=sys.stderr)
        return 2

    if args.corpus_dir:
        corpus_dir = Path(args.corpus_dir)
    else:
        SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
        corpus_dir = Path(
            tempfile.mkdtemp(prefix="embed_workers_bench_", dir=SCRATCH_ROOT)
        )
    record_path = Path(args.record)

    offending = guard_scratch_paths([corpus_dir, record_path])
    if offending:
        joined = ", ".join(str(path) for path in offending)
        print(
            f"error: scratch guard rejected paths inside {PRODUCTION_ROOT}: {joined}",
            file=sys.stderr,
        )
        return 2

    endpoint, embed_retry = load_embed_settings(Path(args.config))

    owned_clients: list[httpx.Client] = []
    if http_client is not None:
        probe_client = measure_client = http_client
    else:
        probe_client = httpx.Client(timeout=PROBE_TIMEOUT)
        measure_client = httpx.Client(timeout=MEASURE_TIMEOUT)
        owned_clients.extend([probe_client, measure_client])

    try:
        probe = probe_endpoint(probe_client, endpoint)
        if not probe.ok:
            print(f"error: probe abort: {probe.reason}", file=sys.stderr)
            return 1

        corpus_paths = build_scratch_corpus(corpus_dir, args.corpus_size, args.seed)
        service = EmbeddingService(endpoint, embed_retry, measure_client)
        date_iso = datetime.now(UTC).isoformat(timespec="seconds")
        results: list[dict[str, Any]] = []
        for workers in worker_counts:
            row = measure_one(service, corpus_paths, workers)
            row["endpoint"] = endpoint
            row["date"] = date_iso
            results.append(row)

        record = {
            "endpoint": endpoint,
            "date": date_iso,
            "workers_tested": worker_counts,
            "corpus_size": args.corpus_size,
            "seed": args.seed,
            "corpus_dir": str(corpus_dir),
            "probe": {"ok": probe.ok, "reason": probe.reason},
            "results": results,
        }
        write_record(record_path, record)
        _print_summary(record)
        print(f"record: {record_path}")
        return 0
    finally:
        for client in owned_clients:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
