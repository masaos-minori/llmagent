"""scripts/agent/shared/__init__.py

Cross-cutting enums, exceptions, and models for the agent layer.

Canonical sources:
  - RetrievalMode                     -> agent.memory.enums
  - RiskLevel, ApprovalDecisionType   -> agent.tool_enums

Import rules:
  - May import from shared/ (external only) and stdlib.
  - Must NOT import from agent/commands/, agent/services/, agent/memory/, or agent/repl.
"""
