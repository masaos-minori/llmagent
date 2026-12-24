#!/usr/bin/env python3
"""scripts/rag/ingestion/pipeline_utils.py

Shared I/O utilities for the RAG ingestion pipeline.
"""

from __future__ import annotations

import hashlib
import os
import re
import threading
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, TypedDict

import httpx
import orjson
from shared.logger import Logger

from rag.enums import IngestionFailureReason
from rag.exceptions import ChunkFormatError, PipelineValidationError
from rag.models_data import ChunkDocument, CrawlDocument
from rag.models_result import SkipInfo

logger = Logger(__name__, "/opt/llm/logs/pipeline.log")

# --- Artifact envelope (validated on read for both artifact types) ---

ENVELOPE_SCHEMA_VERSION = "1"
ARTIFACT_TYPE_CRAWL = "crawl"
ARTIFACT_TYPE_CHUNK = "chunk"
CREATED_BY_BY_TYPE: dict[str, str] = {
    ARTIFACT_TYPE_CRAWL: "crawler",
    ARTIFACT_TYPE_CHUNK: "chunk_splitter",
}
ENVELOPE_KEYS = frozenset(
    {"schema_version", "artifact_type", "created_by", "generation_id"}
)
_GENERATION_ID_RE = re.compile(r"[0-9a-f]{16}")
# Generation-scoped chunk file name: {stem}-{generation_id}-{idx:04d}.json
_CHUNK_NAME_RE = re.compile(r"(?P<stem>.+)-(?P<gen>[0-9a-f]{16})-(?P<idx>\d{4,})\.json")
_MANIFEST_SUFFIX = ".manifest"
_POINTER_SUFFIX = ".active"
_TEMP_SUFFIX = ".tmp"


# --- Strict TypedDicts for crawl/chunk payloads (Phase 1) ---


class CrawlJsonPayload(TypedDict):
    """Strict TypedDict for crawl JSON payload — all keys mandatory."""

    url: str
    content: str
    title: str | None
    lang: str
    code_blocks: list[str]
    etag: str | None
    last_modified: str | None
    fetched_at: str
    schema_version: str
    artifact_type: str
    created_by: str
    generation_id: str


class ChunkMetadata(TypedDict):
    """Strict TypedDict for the document-level metadata shared across chunk files.

    This module owns the eight grouping keys: the generation-id digest key tuple is
    derived from the declaration order below. All eight keys are required by static
    typing and the digest reads them with strict indexing, so a mapping missing one
    raises KeyError at digest time instead of hashing a placeholder.
    """

    url: str
    title: str
    lang: str
    fetched_at: str
    etag: str | None
    last_modified: str | None
    source_file: str
    chunking_strategy: str


# Declaration order is the grouping contract the golden generation ids depend on.
_KEY_FIELDS = tuple(ChunkMetadata.__annotations__)


def validate_envelope(data: dict[str, Any], expected_type: str, label: str) -> str:
    """Validate the artifact envelope of *data* and return its generation id.

    Checks presence, string type, the supported schema version, the artifact type
    (a cross-artifact-type read is rejected), the allowed `created_by`, and the
    generation id shape. Raises ChunkFormatError on any violation.
    """
    for key in sorted(ENVELOPE_KEYS):
        val = data.get(key)
        if not isinstance(val, str) or not val:
            raise ChunkFormatError(f"{label}: missing or invalid envelope '{key}'")
    version = data["schema_version"]
    if version != ENVELOPE_SCHEMA_VERSION:
        raise ChunkFormatError(
            f"{label}: unsupported schema_version {version!r}"
            f" (supported: {ENVELOPE_SCHEMA_VERSION!r})"
        )
    artifact_type = data["artifact_type"]
    if artifact_type != expected_type:
        raise ChunkFormatError(
            f"{label}: artifact_type {artifact_type!r} is not {expected_type!r}"
        )
    created_by = data["created_by"]
    if created_by != CREATED_BY_BY_TYPE[expected_type]:
        raise ChunkFormatError(f"{label}: unexpected created_by {created_by!r}")
    generation_id: str = data["generation_id"]
    if not _GENERATION_ID_RE.fullmatch(generation_id):
        raise ChunkFormatError(f"{label}: invalid generation_id {generation_id!r}")
    return generation_id


def _digest16(parts: Sequence[object]) -> str:
    """Return the first 16 hex characters of SHA-256 over the canonical JSON of parts."""
    return hashlib.sha256(orjson.dumps(list(parts))).hexdigest()[:16]


def compute_crawl_generation_id(
    url: str, content: str, code_blocks: Sequence[str]
) -> str:
    """Return the deterministic generation id of one crawl artifact."""
    return _digest16([url, content, list(code_blocks)])


def compute_chunk_generation_id(
    metadata: Mapping[str, object], chunks: Sequence[tuple[str, str, str | None]]
) -> str:
    """Return the deterministic generation id of one chunk set.

    Hashes the grouping-key fields in a fixed order plus the ordered chunk
    (type, content, normalized content) triples, so a rebuild of identical content
    yields the same id.
    """
    return _digest16(
        [metadata[key] for key in _KEY_FIELDS] + [[list(c) for c in chunks]]
    )


def _validate_str(data: dict[str, Any], key: str, label: str) -> str:
    """Validate that *key* maps to a non-empty string; raise ChunkFormatError otherwise."""
    val = data.get(key)
    if not isinstance(val, str) or not val:
        raise ChunkFormatError(f"{label}: missing or invalid '{key}'")
    return val


def _validate_str_or_empty(data: dict[str, Any], key: str, label: str) -> str:
    """Validate that *key* maps to a string (may be empty); reject None/wrong type."""
    val = data.get(key)
    if not isinstance(val, str):
        raise ChunkFormatError(f"{label}: missing or invalid '{key}'")
    return val


def _validate_nullable_str(data: dict[str, Any], key: str, label: str) -> str | None:
    """Validate that *key* maps to str | None (may be absent); raise ChunkFormatError on wrong type."""
    val = data.get(key)
    if val is not None and not isinstance(val, str):
        raise ChunkFormatError(
            f"{label}: '{key}' must be str or null, got {type(val).__name__}"
        )
    return val


def _validate_list_of_str(data: dict[str, Any], key: str, label: str) -> list[str]:
    """Validate that *key* maps to a list[str]; raise ChunkFormatError otherwise."""
    val = data.get(key)
    if not isinstance(val, list):
        raise ChunkFormatError(f"{label}: '{key}' must be list[str]")
    for item in val:
        if not isinstance(item, str):
            raise ChunkFormatError(f"{label}: '{key}' contains non-str element")
    return val


def _validate_int_non_negative(data: dict[str, Any], key: str, label: str) -> int:
    """Validate that *key* maps to a non-negative int; reject bool before int."""
    val = data.get(key)
    if isinstance(val, bool):
        raise ChunkFormatError(f"{label}: '{key}' must not be bool")
    if not isinstance(val, int) or val < 0:
        raise ChunkFormatError(f"{label}: '{key}' must be non-negative int")
    return val


def read_crawl_json(path: Path) -> CrawlDocument:
    """Read and validate a crawl JSON file; return a CrawlDocument.

    The accepted key set is the crawl domain keys plus ``ENVELOPE_KEYS``; any
    other key raises. Raises ChunkFormatError on any validation failure.
    """
    try:
        raw = path.read_bytes()
    except OSError as e:
        raise ChunkFormatError(f"Failed to read crawl file: {path}: {e}") from e
    try:
        data = orjson.loads(raw)
    except orjson.JSONDecodeError as e:
        raise ChunkFormatError(f"JSON parse error in crawl file {path}: {e}") from e
    if not isinstance(data, dict):
        raise ChunkFormatError(
            f"Expected JSON object in crawl file {path}, got {type(data).__name__}"
        )
    # Exact key-set check: missing keys and unknown keys
    required_keys = {
        "url",
        "content",
        "title",
        "lang",
        "code_blocks",
        "etag",
        "last_modified",
        "fetched_at",
    }
    actual_keys = set(data.keys())
    missing = required_keys - actual_keys
    if missing:
        raise ChunkFormatError(f"Missing keys in crawl payload: {sorted(missing)}")
    extra = actual_keys - required_keys - ENVELOPE_KEYS
    if extra:
        raise ChunkFormatError(f"Unknown keys in crawl payload: {sorted(extra)}")
    validate_envelope(data, ARTIFACT_TYPE_CRAWL, "crawl")
    # Per-field validation
    url = _validate_str(data, "url", "crawl")
    content = _validate_str_or_empty(data, "content", "crawl")
    title = _validate_nullable_str(data, "title", "crawl")
    lang = _validate_str(data, "lang", "crawl")
    code_blocks = _validate_list_of_str(data, "code_blocks", "crawl")
    etag = _validate_nullable_str(data, "etag", "crawl")
    last_modified = _validate_nullable_str(data, "last_modified", "crawl")
    fetched_at = _validate_str(data, "fetched_at", "crawl")
    # Cross-field rule: empty content requires non-empty code_blocks
    if not content and not code_blocks:
        raise ChunkFormatError(
            "crawl: empty 'content' requires non-empty 'code_blocks'"
        )
    return CrawlDocument(
        url=url,
        title=title or "",
        lang=lang,
        content=content,
        code_blocks=code_blocks,
        etag=etag,
        last_modified=last_modified,
        fetched_at=fetched_at,
    )


def read_chunk_json(path: Path) -> ChunkDocument:
    """Read and validate a chunk JSON file; return ChunkDocument.

    The accepted key set is the chunk domain keys plus ``ENVELOPE_KEYS``; any
    other key raises. Raises ChunkFormatError on any validation failure.
    """
    try:
        raw = path.read_bytes()
    except OSError as e:
        raise ChunkFormatError(f"Failed to read chunk file: {path}: {e}") from e
    try:
        data = orjson.loads(raw)
    except orjson.JSONDecodeError as e:
        raise ChunkFormatError(f"JSON parse error in chunk file {path}: {e}") from e
    if not isinstance(data, dict):
        raise ChunkFormatError(
            f"Expected JSON object in chunk file {path}, got {type(data).__name__}"
        )
    # Exact key-set check: missing keys and unknown keys
    required_keys = {
        "url",
        "content",
        "title",
        "lang",
        "code_blocks",
        "etag",
        "last_modified",
        "normalized_content",
        "chunk_index",
        "source_file",
        "chunk_type",
        "chunking_strategy",
        "fetched_at",
    }
    actual_keys = set(data.keys())
    missing = required_keys - actual_keys
    if missing:
        raise ChunkFormatError(f"Missing keys in chunk payload: {sorted(missing)}")
    extra = actual_keys - required_keys - ENVELOPE_KEYS
    if extra:
        raise ChunkFormatError(f"Unknown keys in chunk payload: {sorted(extra)}")
    generation_id = validate_envelope(data, ARTIFACT_TYPE_CHUNK, "chunk")
    # Per-field validation
    url = _validate_str(data, "url", "chunk")
    content = _validate_str(data, "content", "chunk")
    title = _validate_nullable_str(data, "title", "chunk")
    lang = _validate_str(data, "lang", "chunk")
    code_blocks = _validate_list_of_str(data, "code_blocks", "chunk")
    etag = _validate_nullable_str(data, "etag", "chunk")
    last_modified = _validate_nullable_str(data, "last_modified", "chunk")
    normalized_content = _validate_nullable_str(data, "normalized_content", "chunk")
    chunk_index = _validate_int_non_negative(data, "chunk_index", "chunk")
    source_file = _validate_str_or_empty(data, "source_file", "chunk")
    chunk_type = _validate_str(data, "chunk_type", "chunk")
    if chunk_type not in ("text", "code"):
        raise ChunkFormatError(f"Invalid chunk_type in chunk payload: {chunk_type!r}")
    chunking_strategy = _validate_str(data, "chunking_strategy", "chunk")
    fetched_at = _validate_str(data, "fetched_at", "chunk")
    return ChunkDocument(
        url=url,
        title=title or "",
        lang=lang,
        content=content,
        code_blocks=code_blocks,
        etag=etag,
        last_modified=last_modified,
        chunking_strategy=chunking_strategy,
        normalized_content=normalized_content,
        chunk_index=chunk_index,
        source_file=source_file,
        chunk_type=chunk_type,
        fetched_at=fetched_at,
        generation_id=generation_id,
    )


class ChunkReadCache:
    """Run-scoped memo over read_chunk_json: one parse per file per run.

    The memo key is ``(path, st_mtime_ns, st_size)``, so an edited file is
    re-read. A stored ChunkFormatError is re-raised as the same exception
    object so every ``except ChunkFormatError`` site behaves as before. An
    OSError from ``stat`` propagates and is never cached. One lock guards the
    memo dict; a racing miss may parse the same file twice but never corrupts
    the memo.
    """

    def __init__(self) -> None:
        self._memo: dict[tuple[Path, int, int], ChunkDocument | ChunkFormatError] = {}
        self._lock = threading.Lock()

    def __call__(self, path: Path) -> ChunkDocument:
        """Return the validated document for *path*, parsing at most once."""
        stat_result = path.stat()
        key = (path, stat_result.st_mtime_ns, stat_result.st_size)
        with self._lock:
            entry = self._memo.get(key)
        if isinstance(entry, ChunkFormatError):
            raise entry
        if entry is not None:
            return entry
        # Miss: parse outside the lock via the module-global name, so a patch
        # of pipeline_utils.read_chunk_json observes every parse.
        try:
            doc = read_chunk_json(path)
        except ChunkFormatError as e:
            with self._lock:
                self._memo.setdefault(key, e)
            raise
        with self._lock:
            self._memo.setdefault(key, doc)
        return doc

    def clear(self) -> None:
        """Empty the memo; called at the start and end of every ingestion run."""
        with self._lock:
            self._memo.clear()


def collect_source_files(
    rag_src_dir: Path, target: Path | None = None
) -> tuple[list[Path], list[SkipInfo]]:
    """Return (files_to_process, skipped) from rag_src_dir."""
    if target is not None:
        if not target.exists():
            return [], [SkipInfo(path=str(target), reason="file not found")]
        return [target], []
    files = sorted(rag_src_dir.glob("*.json"))
    return files, []


# --- Generation manifest, pointer, validation (flat chunk/ layout) ---


def chunk_file_name(stem: str, generation_id: str, idx: int) -> str:
    """Return the generation-scoped chunk file name."""
    return f"{stem}-{generation_id}-{idx:04d}.json"


def manifest_path(chunk_dir: Path, stem: str, generation_id: str) -> Path:
    """Return the manifest path of one generation."""
    return chunk_dir / f"{stem}-{generation_id}{_MANIFEST_SUFFIX}"


def pointer_path(chunk_dir: Path, stem: str) -> Path:
    """Return the active-generation pointer path of one source document."""
    return chunk_dir / f"{stem}{_POINTER_SUFFIX}"


def temp_path_for(final: Path) -> Path:
    """Return the temp name of a final generation file: its name plus the temp suffix."""
    return final.with_name(final.name + _TEMP_SUFFIX)


def leftover_temp_files(chunk_dir: Path, stem: str) -> list[Path]:
    """Return the temp chunk, manifest, and pointer files of *stem* in *chunk_dir*.

    The three shapes are composed from this module's suffix constants. An
    absent *chunk_dir* yields an empty list. Glob metacharacters in a stem are
    not escaped (pre-existing, chunkrev010 UNK-03).
    """
    if not chunk_dir.exists():
        return []
    return [
        *chunk_dir.glob(f"{stem}-*.json{_TEMP_SUFFIX}"),
        *chunk_dir.glob(f"{stem}-*{_MANIFEST_SUFFIX}{_TEMP_SUFFIX}"),
        *chunk_dir.glob(f"{stem}{_POINTER_SUFFIX}{_TEMP_SUFFIX}"),
    ]


def build_manifest(generation_id: str, files: Sequence[Path]) -> dict[str, Any]:
    """Return the manifest of a generation: id, expected count, names, and hashes."""
    entries = [
        {"name": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        for p in sorted(files, key=lambda p: p.name)
    ]
    return {
        "schema_version": ENVELOPE_SCHEMA_VERSION,
        "generation_id": generation_id,
        "expected_count": len(entries),
        "files": entries,
    }


def _read_manifest(path: Path, generation_id: str) -> dict[str, Any]:
    try:
        manifest = orjson.loads(path.read_bytes())
    except (OSError, orjson.JSONDecodeError) as e:
        raise ChunkFormatError(f"manifest unreadable: {path.name}: {e}") from e
    if not isinstance(manifest, dict) or manifest.get("generation_id") != generation_id:
        raise ChunkFormatError(f"manifest generation mismatch: {path.name}")
    return manifest


def validate_generation(
    chunk_dir: Path,
    stem: str,
    generation_id: str,
    *,
    moved_dir: Path | None = None,
) -> None:
    """Validate one complete generation; raise ChunkFormatError when it is not usable.

    Checks the manifest, the expected count, that every listed file exists with the
    recorded SHA-256, that each file passes the envelope-validated reader with the
    same generation id, and that chunk indices are exactly 0..n-1.

    A listed file that is no longer in chunk_dir is read from moved_dir when one is
    given (ingestion moves chunk files to registered/ and leaves the manifest).
    """
    manifest = _read_manifest(
        manifest_path(chunk_dir, stem, generation_id), generation_id
    )
    entries = manifest.get("files")
    if not isinstance(entries, list) or manifest.get("expected_count") != len(entries):
        raise ChunkFormatError(
            f"manifest count mismatch for generation {generation_id}"
        )
    indices: list[int] = []
    for entry in entries:
        name = entry.get("name") if isinstance(entry, dict) else None
        digest = entry.get("sha256") if isinstance(entry, dict) else None
        if not isinstance(name, str) or Path(name).name != name:
            raise ChunkFormatError(f"manifest lists an invalid file name: {name!r}")
        path = chunk_dir / name
        if moved_dir is not None and not path.exists():
            path = moved_dir / name
        try:
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError as e:
            raise ChunkFormatError(f"generation file missing: {name}: {e}") from e
        if actual != digest:
            raise ChunkFormatError(f"generation file hash mismatch: {name}")
        doc = read_chunk_json(path)
        if doc.generation_id != generation_id:
            raise ChunkFormatError(f"generation id mismatch in {name}")
        indices.append(doc.chunk_index)
    if sorted(indices) != list(range(len(indices))):
        raise ChunkFormatError(
            f"chunk indices of generation {generation_id} are not contiguous"
        )


def read_pointer(chunk_dir: Path, stem: str) -> str | None:
    """Return the active generation id of *stem*, or None when absent or invalid."""
    try:
        value = pointer_path(chunk_dir, stem).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not _GENERATION_ID_RE.fullmatch(value):
        logger.warning("ignoring invalid active-generation pointer for %s", stem)
        return None
    return value


def write_pointer(chunk_dir: Path, stem: str, generation_id: str) -> None:
    """Activate *generation_id* for *stem* by renaming a temp pointer into place."""
    final = pointer_path(chunk_dir, stem)
    temp = temp_path_for(final)
    try:
        temp.write_text(generation_id, encoding="utf-8")
        os.replace(temp, final)
    except OSError:
        temp.unlink(missing_ok=True)
        raise


def cleanup_other_generations(chunk_dir: Path, stem: str, keep: str | None) -> int:
    """Delete every generation file and manifest of *stem* except generation *keep*.

    None keeps nothing, so every matched generation file and manifest of the
    stem is retired: this is the explicit retire-all case that replaces the
    accidental empty-string behavior (chunkrev010 REQ-003). Runs only after
    activation, so it removes the previous generation and any unreferenced
    leftovers. A failure to remove one file is logged and skipped.
    """
    if not chunk_dir.exists():
        return 0
    pattern = re.compile(
        rf"{re.escape(stem)}-(?P<gen>[0-9a-f]{{16}})(?:-\d{{4,}}\.json|"
        rf"{re.escape(_MANIFEST_SUFFIX)})"
    )
    removed = 0
    for path in chunk_dir.iterdir():
        match = pattern.fullmatch(path.name)
        if not path.is_file() or match is None:
            continue
        # keep is None skips no generation: every matched file is retired.
        if keep is not None and match["gen"] == keep:
            continue
        try:
            path.unlink()
            removed += 1
        except OSError as e:
            logger.error("failed to remove old generation file %s: %s", path, e)
    return removed


def select_active_chunk_files(chunk_dir: Path) -> list[Path]:
    """Return the chunk files to ingest: only the active generation of each stem.

    A generation-scoped file whose id differs from its stem's pointer (or whose stem
    has no valid pointer) is skipped; a name that is not generation-scoped passes
    through unchanged so the strict reader judges it.
    """
    selected: list[Path] = []
    pointers: dict[str, str | None] = {}
    for path in sorted(chunk_dir.glob("*.json")):
        match = _CHUNK_NAME_RE.fullmatch(str(path.name))
        if match is None:
            selected.append(path)
            continue
        stem = match["stem"]
        if stem not in pointers:
            pointers[stem] = read_pointer(chunk_dir, stem)
        if pointers[stem] == match["gen"]:
            selected.append(path)
        else:
            logger.info("skipping non-active generation file: %s", path.name)
    return selected


# --- Failure classification (single shared mapper for ingestion catch points) ---

# Failed-entry shape: (path, typed reason, optional exception text). Consumers:
# embedding.py prepare, file_routing.py route, ingester.py failure drains.
FailedEntry = tuple[Path, str, str | None]


def map_failure_class(exc: BaseException) -> IngestionFailureReason:
    """Map a raised exception to its ``IngestionFailureReason``.

    The single classification point for ingestion catch points: storage errors
    map to ``STORAGE_FAILED``, malformed artifacts to ``PARSE_FAILED``, pipeline
    validation to ``VALIDATION_FAILED``, httpx transport and status errors (fetch
    or embedding failures) to ``EMBEDDING_FAILED``, and anything else, including
    ``TokenizationError``, falls back to ``UNEXPECTED_FAILURE``.
    """
    if isinstance(exc, OSError):
        return IngestionFailureReason.STORAGE_FAILED
    if isinstance(exc, ChunkFormatError):
        return IngestionFailureReason.PARSE_FAILED
    if isinstance(exc, PipelineValidationError):
        return IngestionFailureReason.VALIDATION_FAILED
    if isinstance(exc, (httpx.HTTPStatusError, httpx.RequestError)):
        return IngestionFailureReason.EMBEDDING_FAILED
    return IngestionFailureReason.UNEXPECTED_FAILURE
