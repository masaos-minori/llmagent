"""tests/tools/test_docs_size_exceptions.py
Companion for tools/_docs_size_exceptions.py (toolcov002 REQ-002;
issues/20261225-194709_toolcov002_coverage-measure-tools.md).

The helper is a single name: the `SIZE_EXCEPTIONS` per-file docs-size ceiling table.
It pins that the table is a dict keyed by basename, currently empty (every accepted
file fits `MAX_SIZE`), and that `check_docs_structure.py` imports this same object.
"""

from __future__ import annotations

import pytest

import tools._docs_size_exceptions as helper
from tools.check_docs_structure import SIZE_EXCEPTIONS as IMPORTED_SIZE_EXCEPTIONS

pytestmark = pytest.mark.contract


class TestSizeExceptions:
    def test_table_is_a_plain_dict_of_int_ceilings(self) -> None:
        assert isinstance(helper.SIZE_EXCEPTIONS, dict)
        assert all(
            isinstance(key, str) and isinstance(value, int)
            for key, value in helper.SIZE_EXCEPTIONS.items()
        )

    def test_table_is_currently_empty(self) -> None:
        # Every docs file accepted so far fits MAX_SIZE; a new ceiling is recorded
        # only by a procedure that accepts growth above it.
        assert helper.SIZE_EXCEPTIONS == {}

    def test_check_docs_structure_imports_the_same_object(self) -> None:
        assert IMPORTED_SIZE_EXCEPTIONS is helper.SIZE_EXCEPTIONS
