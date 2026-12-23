#!/usr/bin/env python3
"""scripts/shared/vector_validation.py — the one embedding vector contract.

Defines the rules an embedding vector must satisfy, once, for every layer:
  - the element count (when the caller knows the expected dimension),
  - the element type (a real number; booleans, strings and null are rejected),
  - finiteness (no NaN or Infinity),
  - the float32 range,
and, for the embed endpoint response, the wrapper that carries the vector
(`embedding_from_payload`).

The single definition of the embedding dimension is here (`QWEN3_EMBEDDING_DIMS`,
read through `get_embedding_dims()`). The rule functions still take the expected
dimension from the caller. They return a structured `VectorViolation` instead of
raising, so each call site keeps its own exception type and message wording
(`validate_embedding_blob` is the raising form for stored BLOBs).
A violation never carries vector contents; at most one offending element is described.
"""

import math
import struct
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

FLOAT32_MAX = 3.4028234663852886e38
QWEN3_EMBEDDING_DIMS = 1024

__all__ = [
    "FLOAT32_MAX",
    "QWEN3_EMBEDDING_DIMS",
    "VectorFault",
    "VectorViolation",
    "blob_violation",
    "embedding_from_payload",
    "first_element_violation",
    "get_embedding_bytes",
    "get_embedding_dims",
    "validate_embedding_blob",
]


class VectorFault(StrEnum):
    """The class of rule a vector broke."""

    LENGTH = "length"
    NOT_NUMERIC = "not_numeric"
    NON_FINITE = "non_finite"
    OUT_OF_RANGE = "out_of_range"
    NOT_BYTES = "not_bytes"


@dataclass(frozen=True, slots=True)
class VectorViolation:
    """The first rule a vector broke.

    `index` is the offending element position (None for a whole-vector fault),
    `expected`/`observed` are element counts for a LENGTH fault, and `value_repr`
    describes the single offending element of a finiteness or range fault.
    """

    fault: VectorFault
    index: int | None = None
    type_name: str | None = None
    value_repr: str | None = None
    expected: int | None = None
    observed: int | None = None


def _element_fault(value: object) -> VectorFault | None:
    """Return the fault of one element, or None when it is a valid number."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return VectorFault.NOT_NUMERIC
    try:
        if not math.isfinite(value):
            return VectorFault.NON_FINITE
        if abs(value) > FLOAT32_MAX:
            return VectorFault.OUT_OF_RANGE
    except OverflowError:
        # An int too large to convert to float is out of the float32 range.
        return VectorFault.OUT_OF_RANGE
    return None


def embedding_from_payload(payload: object) -> list[Any] | None:
    """Return the flat candidate vector of a decoded embed endpoint response.

    Applies to the embed endpoint response only. Accepted shapes: the object
    `{"embedding": [v, ...]}` and a list holding exactly one such object, where
    `embedding` is a flat vector or holds exactly one inner vector (the pooled
    form `[{"index": 0, "embedding": [[v, ...]]}]`). Any other shape returns None.
    Element and length rules are not checked here; see `first_element_violation`.
    """
    if isinstance(payload, list):
        if len(payload) != 1:
            return None
        payload = payload[0]
    if not isinstance(payload, dict):
        return None
    embedding = payload.get("embedding")
    if not isinstance(embedding, list) or not embedding:
        return None
    if isinstance(embedding[0], list):
        inner = embedding[0]
        if len(embedding) != 1 or not inner:
            return None
        return inner
    return embedding


def first_element_violation(
    values: Sequence[object], expected_dims: int | None = None
) -> VectorViolation | None:
    """Return the first violation of `values`, or None when the vector is valid.

    The count is checked first when `expected_dims` is given (None skips only that
    rule), then each element in order.
    """
    if expected_dims is not None and len(values) != expected_dims:
        return VectorViolation(
            VectorFault.LENGTH, expected=expected_dims, observed=len(values)
        )
    for index, value in enumerate(values):
        fault = _element_fault(value)
        if fault is not None:
            return VectorViolation(
                fault,
                index=index,
                type_name=type(value).__name__,
                value_repr=repr(value),
            )
    return None


def blob_violation(
    blob: object, expected_dims: int, *, check_finite: bool = True
) -> VectorViolation | None:
    """Return the first violation of a stored float32 BLOB, or None when valid.

    Zero bytes, a length that is not a multiple of four and a length different from
    `expected_dims * 4` are LENGTH faults. With `check_finite`, the first non-finite
    element is reported as NON_FINITE (a float32 BLOB cannot hold an out-of-range or
    non-numeric element).
    """
    if not isinstance(blob, bytes):
        return VectorViolation(VectorFault.NOT_BYTES, type_name=type(blob).__name__)
    if not blob or len(blob) % 4 != 0 or len(blob) != expected_dims * 4:
        return VectorViolation(
            VectorFault.LENGTH, expected=expected_dims, observed=len(blob) // 4
        )
    if check_finite:
        for index, value in enumerate(struct.unpack(f"<{expected_dims}f", blob)):
            if not math.isfinite(value):
                return VectorViolation(
                    VectorFault.NON_FINITE,
                    index=index,
                    type_name="float",
                    value_repr=repr(value),
                )
    return None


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
