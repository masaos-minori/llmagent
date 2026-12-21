#!/usr/bin/env python3
"""scripts/db/store_protocols.py

Public storage-layer contracts for the RAG pipeline and session/memory layers.

Embedding helpers (used by implementations and callers):
  get_embedding_dims()     — return Qwen3 embedding dimension count (1024)
  get_embedding_bytes()    — return expected float32 BLOB byte size
  validate_embedding_blob(blob) — raises TypeError/ValueError on wrong size

Import surface: embedding helpers are imported directly from `db/store_protocols.py`; there is no `db/store.py` facade — do not add one.
"""

from shared.vector_validation import VectorFault, blob_violation

QWEN3_EMBEDDING_DIMS = 1024


def get_embedding_dims() -> int:
    """Return the Qwen3 embedding dimension count."""
    return QWEN3_EMBEDDING_DIMS


def get_embedding_bytes() -> int:
    """Return expected float32 BLOB size in bytes."""
    return get_embedding_dims() * 4


def validate_embedding_blob(blob: bytes) -> None:
    """Raise TypeError/ValueError if blob is not a valid float32 embedding BLOB.

    The length rules (zero bytes, a size that is not a multiple of four, an unexpected
    size) are the shared contract in `shared.vector_validation`. Finiteness is not
    checked here: the consistency probes count non-finite vectors separately.
    """
    expected_dims = get_embedding_dims()
    violation = blob_violation(blob, expected_dims, check_finite=False)
    if violation is None:
        return
    if violation.fault is VectorFault.NOT_BYTES:
        raise TypeError(f"Embedding must be bytes, got {violation.type_name}")
    raise ValueError(
        f"Embedding BLOB must be {get_embedding_bytes()} bytes "
        f"({expected_dims} float32 dims), got {len(blob)}",
    )
