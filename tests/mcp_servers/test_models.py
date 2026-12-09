"""tests/mcp_servers/test_models.py

Characterization tests for mcp_servers/models.py's shared Pydantic models
(CallToolRequest, CallToolResponse). Locks the name-validation and
strip-normalization behavior that no other test module exercises directly.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from mcp_servers.models import CallToolRequest, CallToolResponse
from mcp_servers.request_contract import StrictRequestModel
from mcp_servers.tool_validators import (
    _MODEL_VALIDATORS,
    register_model_validator,
)
from pydantic import Field, ValidationError


class TestCallToolRequestNameValidation:
    def test_blank_name_raises(self) -> None:
        with pytest.raises(ValidationError, match="Tool name must not be blank"):
            CallToolRequest(name="", args={})

    def test_whitespace_only_name_raises(self) -> None:
        with pytest.raises(ValidationError, match="Tool name must not be blank"):
            CallToolRequest(name="   ", args={})

    def test_name_is_stripped(self) -> None:
        req = CallToolRequest(name="  read_file  ", args={})
        assert req.name == "read_file"

    def test_args_defaults_to_empty_dict(self) -> None:
        req = CallToolRequest(name="read_file")
        assert req.args == {}


class TestValidateArgsWriteBack:
    """`validate_args()` writes the validated dump back to `self.args` (row 5).

    A throwaway strict model registered through the public helper keeps the test
    independent of per-server model modules and of the process-wide registry.
    """

    class _ThrowawayModel(StrictRequestModel):
        path: str = Field(..., min_length=1)
        depth: int = Field(default=3, ge=1)

    @pytest.fixture(autouse=True)
    def _clean_registry(self) -> Iterator[None]:
        yield
        _MODEL_VALIDATORS.pop("__test_writeback__", None)

    def test_registered_model_writes_back_validated_dump(self) -> None:
        register_model_validator("__test_writeback__", self._ThrowawayModel)
        req = CallToolRequest(name="__test_writeback__", args={"path": "/repo"})
        req.validate_args()
        assert req.args == self._ThrowawayModel(path="/repo").model_dump()

    def test_defaulted_field_case_pins_the_validated_dump_hash_difference(self) -> None:
        # A call that omits a defaulted field now receives the default in the
        # write-back, so the MCP ledger hash differs from the pre-change raw-args
        # hash. This is the behavior change the Plan Risks section records.
        register_model_validator("__test_writeback__", self._ThrowawayModel)
        req = CallToolRequest(name="__test_writeback__", args={"path": "/repo"})
        req.validate_args()
        assert req.args == {"path": "/repo", "depth": 3}

    def test_unregistered_name_keeps_noop_and_args_unchanged(self) -> None:
        req = CallToolRequest(name="unknown_tool_writeback_xyz", args={"a": 1})
        req.validate_args()
        assert req.args == {"a": 1}

    def test_extra_field_raises_before_write_back(self) -> None:
        register_model_validator("__test_writeback__", self._ThrowawayModel)
        req = CallToolRequest(
            name="__test_writeback__", args={"path": "/repo", "extra_key": "x"}
        )
        with pytest.raises(ValueError, match="model _ThrowawayModel"):
            req.validate_args()
        # args stay raw on rejection: the call never reaches the handler.
        assert req.args == {"path": "/repo", "extra_key": "x"}


class TestCallToolResponse:
    def test_round_trip(self) -> None:
        resp = CallToolResponse(result="ok", is_error=False)
        assert resp.result == "ok"
        assert resp.is_error is False

    def test_metadata_defaults(self) -> None:
        resp = CallToolResponse(result="ok", is_error=False)
        assert resp.execution_mode == ""
        assert resp.side_effect_applied is False

    def test_metadata_round_trip(self) -> None:
        resp = CallToolResponse(
            result="ok",
            is_error=False,
            dedup_state="replayed",
            execution_mode="preview",
            side_effect_applied=False,
        )
        assert resp.execution_mode == "preview"
        assert resp.side_effect_applied is False

        applied = CallToolResponse(
            result="ok",
            is_error=False,
            execution_mode="applied",
            side_effect_applied=True,
        )
        assert applied.execution_mode == "applied"
        assert applied.side_effect_applied is True

    def test_serialized_key_set(self) -> None:
        resp = CallToolResponse(result="ok", is_error=False)
        assert set(resp.model_dump()) == {
            "result",
            "is_error",
            "dedup_state",
            "execution_mode",
            "side_effect_applied",
            "write_outcome",
            # The code field plan row 9 added to the response model, with its empty default.
            "error_type",
        }
