"""tests/agent/test_tool_call_identity.py

Same-named companion module for scripts/agent/tool_call_identity.py
(testgap001 REQ-006): it imports the module's two classification helpers
directly and pins their boundary — the logical call id is read from the
preparation-phase execution context (the sole key for the tool_call_state row
and the audit idempotency_key), and the dedup retry class is decided by the
registry's declared retry_policy, failing safe to `non_retryable` when the
registry or the tool is absent — so a rename or local behavior change is caught
at the module itself, not only through tool_runner tests.

Marker: characterization. The pins record observed helper behavior against the
producers' shipped declarations.

All fixtures are in-memory registries and hand-built prepared calls: no service
or production state is touched.
"""

from __future__ import annotations

from typing import cast

import pytest
from agent.tool_call_identity import _classify_retry_class, _logical_call_id
from agent.tool_preparation import PreparedToolCall, ToolSpec, _canonical_args_hash
from shared.runtime_tool_registry import RuntimeToolRegistry
from shared.transport_dto import ToolExecutionContext

from tests.agent._producer_registry import make_producer_registry

pytestmark = pytest.mark.characterization


def _call(
    name: str = "grep", *, context_call_id: str = "ctx-call-id"
) -> PreparedToolCall:
    """One prepared call whose top-level id and context id are deliberately distinct."""
    spec = ToolSpec(
        call_id="spec-call-id",
        name=name,
        resource_scopes=(),
        requires_serial=False,
        is_write=False,
    )
    return PreparedToolCall(
        call_id="top-call-id",
        name=name,
        args={},
        spec=spec,
        original_call={
            "id": "top-call-id",
            "function": {"name": name, "arguments": "{}"},
        },
        context=ToolExecutionContext(
            call_id=context_call_id,
            tool=name,
            args_hash=_canonical_args_hash({}),
            operation="call_tool",
            execution_mode="applied",
        ),
    )


class TestLogicalCallId:
    """`_logical_call_id` reads the execution context, nothing else."""

    def test_context_call_id_is_returned_not_the_top_level_field(self) -> None:
        call = _call()
        assert _logical_call_id(call) == "ctx-call-id"
        assert call.call_id == "top-call-id"  # the top-level field stays distinct

    def test_the_id_is_never_derived_or_reformatted(self) -> None:
        raw = "0195a1c2-3d4e-7a80-9000-abcdef012345"
        assert _logical_call_id(_call(context_call_id=raw)) == raw
        assert (
            _logical_call_id(_call(context_call_id="")) == ""
        )  # no validation, no default


class TestRetryClassClassification:
    """`_classify_retry_class` maps the declared policy; absent means non_retryable."""

    def _registry(self) -> RuntimeToolRegistry:
        # `make_producer_registry` resolves as Any here (`tests.agent` is not a
        # package under `--no-namespace-packages`), so the declared type is restated.
        return cast(RuntimeToolRegistry, make_producer_registry())

    def test_absent_registry_classifies_non_retryable(self) -> None:
        assert _classify_retry_class("grep", None) == "non_retryable"

    def test_unregistered_tool_classifies_non_retryable(self) -> None:
        assert (
            _classify_retry_class("no_such_tool", self._registry()) == "non_retryable"
        )

    def test_declared_policies_split_across_both_classes(self) -> None:
        registry = self._registry()
        classes = {
            tool.name: _classify_retry_class(tool.name, registry)
            for tool in registry.all_tools()
        }
        assert set(classes.values()) == {"retryable", "non_retryable"}

    def test_retryable_class_follows_the_declared_retryable_vocabulary(self) -> None:
        registry = self._registry()
        for tool in registry.all_tools():
            expected = tool.retry_policy in {
                "same_logical_call_only",
                "reconcile_then_retry",
            }
            got = _classify_retry_class(tool.name, registry)
            assert (got == "retryable") is expected
            assert got in {"retryable", "non_retryable"}
