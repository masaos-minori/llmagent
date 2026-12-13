"""tests/test_mcp_tool_validators.py
Unit tests for mcp/tool_validators.py and CallToolRequest.validate_args().
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from mcp_servers.models import CallToolRequest
from mcp_servers.request_contract import StrictRequestModel
from mcp_servers.tool_validators import (
    _MODEL_VALIDATORS,
    _VALIDATORS,
    register_model_validator,
    register_validator,
    validate_tool_args,
)
from pydantic import Field


class TestRegisterValidator:
    def test_registered_function_is_stored(self) -> None:
        @register_validator("__test_reg__")
        def _v(args: dict) -> None:
            pass

        assert "__test_reg__" in _VALIDATORS

    def test_register_validator_returns_original_function(self) -> None:
        def _v(args: dict) -> None:
            raise ValueError("bad")

        result = register_validator("__test_ret__")(_v)
        assert result is _v


class TestValidateToolArgs:
    def test_no_registered_validator_is_noop(self) -> None:
        validate_tool_args("unknown_tool_xyz", {"anything": 1})  # must not raise

    def test_registered_validator_called(self) -> None:
        @register_validator("__test_called__")
        def _v(args: dict) -> None:
            if not args.get("x"):
                raise ValueError("x required")

        with pytest.raises(ValueError, match="x required"):
            validate_tool_args("__test_called__", {})

    def test_passing_args_does_not_raise(self) -> None:
        @register_validator("__test_pass__")
        def _v(args: dict) -> None:
            if not args.get("x"):
                raise ValueError("x required")

        validate_tool_args("__test_pass__", {"x": "ok"})  # must not raise


class TestCallToolRequestValidateArgs:
    def test_no_validator_registered_is_noop(self) -> None:
        req = CallToolRequest(name="no_validator_tool_xyz", args={"a": 1})
        req.validate_args()  # must not raise

    def test_validator_raises_on_bad_args(self) -> None:
        @register_validator("__test_req_bad__")
        def _v(args: dict) -> None:
            raise ValueError("always bad")

        req = CallToolRequest(name="__test_req_bad__", args={})
        with pytest.raises(ValueError, match="always bad"):
            req.validate_args()


class TestModelValidatorRegistry:
    """Tests for the model-based validator path (row 1 registry, row 6).

    Uses a throwaway strict model defined here so the test does not import
    per-server model modules; the registry is exercised through the public
    helper only. Registrations are names scoped to this module and are cleaned
    up so they do not leave entries in the process-wide registry.
    """

    class _ThrowawayModel(StrictRequestModel):
        path: str = Field(..., min_length=1)

    @pytest.fixture(autouse=True)
    def _clean_registry(self) -> Iterator[None]:
        yield
        for name in ("__test_model_reg__", "__test_model_pass__"):
            _MODEL_VALIDATORS.pop(name, None)

    def test_registered_name_resolves_to_model(self) -> None:
        model = register_model_validator("__test_model_reg__", self._ThrowawayModel)
        assert model is self._ThrowawayModel
        assert _MODEL_VALIDATORS["__test_model_reg__"] is self._ThrowawayModel

    def test_valid_args_return_validated_dump(self) -> None:
        register_model_validator("__test_model_pass__", self._ThrowawayModel)
        dump = validate_tool_args("__test_model_pass__", {"path": "/repo"})
        assert dump == self._ThrowawayModel(path="/repo").model_dump()

    def test_unregistered_name_still_noops(self) -> None:
        assert validate_tool_args("unknown_tool_model_xyz", {"anything": 1}) is None

    def test_handwritten_path_still_runs_when_both_are_registered(self) -> None:
        register_model_validator("__test_model_reg__", self._ThrowawayModel)

        @register_validator("__test_model_reg__")
        def _v(args: dict[str, object]) -> None:
            # Runs on the validated values: coercion happens on the model path.
            if args.get("path") == "nope":
                raise ValueError("handwritten constraint failed")

        with pytest.raises(ValueError, match="handwritten constraint failed"):
            validate_tool_args("__test_model_reg__", {"path": "nope"})
        _VALIDATORS.pop("__test_model_reg__", None)

    def test_extra_field_raises_valueerror_without_echoing_values(self) -> None:
        register_model_validator("__test_model_reg__", self._ThrowawayModel)
        with pytest.raises(ValueError, match="model _ThrowawayModel") as exc_info:
            validate_tool_args(
                "__test_model_reg__", {"path": "/secret-path", "extra_key": "leak"}
            )
        message = str(exc_info.value)
        assert "extra_key" in message
        assert "/secret-path" not in message
        assert "leak" not in message


class TestGitCommitValidator:
    def test_blank_message_raises(self) -> None:
        with pytest.raises(ValueError, match="message must not be blank"):
            validate_tool_args("git_commit", {"repo_path": "/repo", "message": "  "})

    def test_relative_repo_path_raises(self) -> None:
        with pytest.raises(ValueError, match="repo_path must be absolute"):
            validate_tool_args(
                "git_commit", {"repo_path": "relative/path", "message": "fix"}
            )

    def test_valid_args_pass(self) -> None:
        validate_tool_args("git_commit", {"repo_path": "/repo", "message": "fix bug"})


class TestGitPushValidator:
    def test_relative_repo_path_raises(self) -> None:
        with pytest.raises(ValueError, match="repo_path must be absolute"):
            validate_tool_args(
                "git_push", {"repo_path": "relative", "remote": "origin"}
            )

    def test_blank_remote_raises(self) -> None:
        with pytest.raises(ValueError, match="remote must not be blank"):
            validate_tool_args("git_push", {"repo_path": "/repo", "remote": ""})

    def test_valid_args_pass(self) -> None:
        # `branch` is required by GitPushRequest once the model is registered under
        # `git_push` (row 1), so the set stays valid in both states: with only the
        # handwritten validator, and with the model registered.
        validate_tool_args(
            "git_push", {"repo_path": "/repo", "remote": "origin", "branch": "main"}
        )


class TestTriggerWorkflowValidator:
    def test_blank_repo_raises(self) -> None:
        with pytest.raises(ValueError, match="repo must not be blank"):
            validate_tool_args(
                "trigger_workflow", {"repo": "", "workflow_id": "ci.yml"}
            )

    def test_blank_workflow_id_raises(self) -> None:
        with pytest.raises(ValueError, match="workflow_id must not be blank"):
            validate_tool_args(
                "trigger_workflow", {"repo": "myorg/myrepo", "workflow_id": ""}
            )

    def test_valid_args_pass(self) -> None:
        validate_tool_args(
            "trigger_workflow", {"repo": "myorg/myrepo", "workflow_id": "ci.yml"}
        )


class TestShellRunValidator:
    def test_empty_token_raises(self) -> None:
        with pytest.raises(ValueError, match="argv must be a list of non-empty tokens"):
            validate_tool_args("shell_run", {"argv": [""]})

    def test_empty_vector_raises(self) -> None:
        with pytest.raises(ValueError, match="argv must be a non-empty list of tokens"):
            validate_tool_args("shell_run", {"argv": []})

    def test_non_vector_form_raises(self) -> None:
        with pytest.raises(ValueError, match="argv must be a non-empty list of tokens"):
            validate_tool_args("shell_run", {"argv": "echo hello"})

    def test_valid_vector_passes(self) -> None:
        validate_tool_args("shell_run", {"argv": ["echo", "hello"]})


class TestHandwrittenValidatorRunsBeforeModel:
    """Pins the order for one tool name that carries both validators (REQ-005).

    A name registered in both registries must answer with the handwritten message when
    the handwritten check fails, so the pinned texts below name the producing path. Uses
    the module-scoped synthetic names and the throwaway model pattern of
    `TestModelValidatorRegistry`; both registries are cleaned in teardown.
    """

    class _PairModel(StrictRequestModel):
        message: str = Field(..., min_length=1)

    _NAME = "__test_pair_order__"

    @pytest.fixture(autouse=True)
    def _clean_registries(self) -> Iterator[None]:
        @register_validator(self._NAME)
        def _v(args: dict[str, object]) -> None:
            message = args.get("message", "")
            if not isinstance(message, str) or not message.strip():
                raise ValueError("message must not be blank")

        register_model_validator(self._NAME, self._PairModel)
        yield
        _VALIDATORS.pop(self._NAME, None)
        _MODEL_VALIDATORS.pop(self._NAME, None)

    def test_handwritten_failure_wins_over_the_model(self) -> None:
        # The model rejects `branch` too, so the pinned text proves the handwritten
        # validator answered first.
        with pytest.raises(ValueError, match="message must not be blank") as exc_info:
            validate_tool_args(self._NAME, {"message": "  ", "branch": "main"})
        assert "invalid fields" not in str(exc_info.value)

    def test_handwritten_pass_then_the_model_rejects(self) -> None:
        with pytest.raises(
            ValueError, match=r"model _PairModel: invalid fields: branch"
        ):
            validate_tool_args(self._NAME, {"message": "ok", "branch": "main"})

    def test_unknown_field_names_the_field_without_echoing_the_value(self) -> None:
        with pytest.raises(ValueError, match="invalid fields: extra_key") as exc_info:
            validate_tool_args(
                self._NAME, {"message": "ok", "extra_key": "/secret-value"}
            )
        message = str(exc_info.value)
        assert "extra_key" in message
        assert "/secret-value" not in message
