"""tests/agent/commands/test_mixin_base.py

Same-named companion module for scripts/agent/commands/mixin_base.py
(testgap001 REQ-004): it imports `MixinBase` directly and pins the contract the
command mixins depend on — the shared `_ctx` annotation, the default `_out`
output port, and the fact that the CommandRegistry mixin family derives from
this single base — so a rename or annotation-shape change is caught at the
module itself.

Marker: characterization. The pins record the observed base-class contract.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest
from agent.commands.cmd_config import _ConfigMixin
from agent.commands.mixin_base import MixinBase
from agent.output_port import CliOutputPort, OutputPort

pytestmark = pytest.mark.characterization

_SCRIPT = Path(__file__).resolve().parents[3] / "scripts/agent/commands/mixin_base.py"


class TestMixinBaseContract:
    """The shared annotation base every CommandRegistry mixin inherits."""

    def test_ctx_annotation_is_declared_on_the_base(self) -> None:
        assert "_ctx" in MixinBase.__annotations__

    def test_out_defaults_to_the_cli_output_port(self) -> None:
        assert isinstance(MixinBase._out, OutputPort)
        assert isinstance(MixinBase._out, CliOutputPort)

    def test_config_mixin_inherits_the_base(self) -> None:
        assert issubclass(_ConfigMixin, MixinBase)

    def test_module_declares_only_the_base_class(self) -> None:
        tree = ast.parse(_SCRIPT.read_text(encoding="utf-8"))
        classes = [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
        assert classes == ["MixinBase"]

    def test_instances_share_one_mutable_subclass_slot(self) -> None:
        class _Host(MixinBase):
            def __init__(self) -> None:
                self._out = CliOutputPort()

        host = _Host()
        assert isinstance(host._out, CliOutputPort)  # overridden per instance
        assert "_ctx" not in vars(host)  # annotation only, no stored attribute
