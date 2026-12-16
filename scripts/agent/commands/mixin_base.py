"""scripts/agent/commands/mixin_base.py

Common type-annotation base for all CommandRegistry mixin classes.

Each mixin inherits MixinBase so that the _ctx: AgentContext annotation
is declared exactly once rather than repeated in every mixin body.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from agent.commands.output_port import CliOutputPort, OutputPort

if TYPE_CHECKING:
    from agent.context import AgentContext


class MixinBase:
    """Shared annotation base for CommandRegistry mixins.

    Declares _ctx so all mixin subclasses satisfy the type checker without
    each repeating 'if TYPE_CHECKING: _ctx: AgentContext'.
    Provides shared helpers used across multiple mixins.
    """

    _ctx: AgentContext
    _out: OutputPort = CliOutputPort()  # overridden by CommandRegistry.__init__
