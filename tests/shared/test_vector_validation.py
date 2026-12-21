"""Rejection-class tests for the shared embedding vector contract.

The contract (REQ-001 of the embedding validation plan, ragrem009) is: exact element
count when the caller supplies a dimension, a numeric element type that rejects
booleans, finiteness, and the float32 range.
"""

import math
import struct

import pytest
from shared.vector_validation import (
    FLOAT32_MAX,
    VectorFault,
    blob_violation,
    embedding_from_payload,
    first_element_violation,
)

pytestmark = pytest.mark.contract


class TestFirstElementViolation:
    @pytest.mark.parametrize(
        ("values", "fault", "index", "type_name"),
        [
            ([True], VectorFault.NOT_NUMERIC, 0, "bool"),
            ([1.0, False], VectorFault.NOT_NUMERIC, 1, "bool"),
            (["a"], VectorFault.NOT_NUMERIC, 0, "str"),
            ([1.0, 2.0, None], VectorFault.NOT_NUMERIC, 2, "NoneType"),
            ([math.nan], VectorFault.NON_FINITE, 0, "float"),
            ([1.0, math.inf], VectorFault.NON_FINITE, 1, "float"),
            ([-math.inf], VectorFault.NON_FINITE, 0, "float"),
            ([1.0, 1e300], VectorFault.OUT_OF_RANGE, 1, "float"),
            ([-1e300], VectorFault.OUT_OF_RANGE, 0, "float"),
            ([3.5e38], VectorFault.OUT_OF_RANGE, 0, "float"),
            ([10**400], VectorFault.OUT_OF_RANGE, 0, "int"),
        ],
    )
    def test_element_rejection_classes(self, values, fault, index, type_name):
        violation = first_element_violation(values)
        assert violation is not None
        assert violation.fault is fault
        assert violation.index == index
        assert violation.type_name == type_name

    def test_value_repr_describes_only_the_offending_element(self):
        violation = first_element_violation([0.5, 1e300, 0.25])
        assert violation is not None
        assert violation.value_repr == repr(1e300)

    @pytest.mark.parametrize("values", [[1.0], [1, 2.5], [3.4e38], [0.0, -0.0]])
    def test_valid_vectors_are_accepted(self, values):
        assert first_element_violation(values) is None

    def test_float32_max_boundary_is_accepted(self):
        assert first_element_violation([FLOAT32_MAX, -FLOAT32_MAX]) is None

    def test_wrong_length_is_a_length_fault(self):
        violation = first_element_violation([1.0, 2.0], expected_dims=3)
        assert violation is not None
        assert violation.fault is VectorFault.LENGTH
        assert (violation.expected, violation.observed) == (3, 2)
        assert violation.index is None

    def test_length_is_checked_before_elements(self):
        violation = first_element_violation([math.nan], expected_dims=2)
        assert violation is not None
        assert violation.fault is VectorFault.LENGTH

    def test_exact_length_is_accepted(self):
        assert first_element_violation([1.0, 2.0, 3.0], expected_dims=3) is None

    @pytest.mark.parametrize("size", [1, 7, 384])
    def test_no_expected_dimension_accepts_any_length(self, size):
        assert first_element_violation([0.1] * size) is None


def _blob(*values: float) -> bytes:
    return struct.pack(f"<{len(values)}f", *values)


class TestBlobViolation:
    def test_valid_blob_is_accepted(self):
        assert blob_violation(_blob(1.0, 2.0, 3.0), 3) is None

    def test_zero_bytes_is_a_length_fault(self):
        violation = blob_violation(b"", 3)
        assert violation is not None
        assert violation.fault is VectorFault.LENGTH
        assert violation.observed == 0

    def test_non_multiple_of_four_is_a_length_fault(self):
        violation = blob_violation(b"\x00" * 11, 3)
        assert violation is not None
        assert violation.fault is VectorFault.LENGTH

    def test_unexpected_length_reports_observed_dimension(self):
        violation = blob_violation(_blob(1.0, 2.0), 3)
        assert violation is not None
        assert violation.fault is VectorFault.LENGTH
        assert (violation.expected, violation.observed) == (3, 2)

    def test_non_bytes_is_not_bytes(self):
        violation = blob_violation("text", 3)
        assert violation is not None
        assert violation.fault is VectorFault.NOT_BYTES
        assert violation.type_name == "str"

    def test_non_finite_element_is_reported_with_its_index(self):
        violation = blob_violation(_blob(1.0, math.nan, 3.0), 3)
        assert violation is not None
        assert violation.fault is VectorFault.NON_FINITE
        assert violation.index == 1

    def test_finiteness_scan_can_be_disabled(self):
        assert blob_violation(_blob(1.0, math.inf, 3.0), 3, check_finite=False) is None


class TestEmbeddingFromPayload:
    """The embed response wrapper: both accepted shapes and every rejected one."""

    @pytest.mark.parametrize(
        "payload",
        [
            {"embedding": [1.0, 2.0]},
            {"embedding": [[1.0, 2.0]]},
            [{"embedding": [1.0, 2.0]}],
            [{"index": 0, "embedding": [[1.0, 2.0]]}],
        ],
    )
    def test_accepted_shapes_return_the_flat_vector(self, payload: object) -> None:
        assert embedding_from_payload(payload) == [1.0, 2.0]

    @pytest.mark.parametrize(
        "payload",
        [
            [],
            [{"embedding": [1.0]}, {"embedding": [2.0]}],
            [1.0],
            {"embedding": [[1.0], [2.0]]},
            {"embedding": [[]]},
            {},
            {"embedding": "x"},
            {"embedding": None},
            {"embedding": []},
            "x",
            3,
            None,
        ],
    )
    def test_rejected_shapes_return_none(self, payload: object) -> None:
        assert embedding_from_payload(payload) is None
