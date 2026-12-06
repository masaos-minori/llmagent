"""scripts/agent/shared/models.py

Cross-cutting frozen dataclass DTOs for the agent layer.

No audit record shape has a local copy here (REQ-005, Plan `auditsql003` row 7):
emitters read the contract shape from `audit_store.events`. `ApprovalGrant` is the
grant proof the approval gate issues, not an emitted record shape, so it stays.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ApprovalGrant:
    """Proof that the approval gate authorized one specific prepared call.

    Issued by the approval gate (tool_approval) and re-checked at execution and
    at the repository gateway; single-use enforcement lives in the gateway, not
    in this model. `args_hash` is the hex sha256 of canonical-JSON args, the
    same computation as `ToolExecutionContext.args_hash`, so a re-bound or
    edited call fails the comparison. `issued_at`/`expires_at` are epoch
    seconds; the expiry horizon is a tool_approval module constant.
    """

    tool: str
    args_hash: str
    mode: str  # approval decision mode that issued the grant
    issued_at: float
    expires_at: float
