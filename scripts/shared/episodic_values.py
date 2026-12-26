#!/usr/bin/env python3
"""scripts/shared/episodic_values.py — the one episodic vocabulary contract home.

Defines the canonical episodic values once, as a stdlib-only leaf that both `db` and
`agent` may import: the event types, the resolution states, the relation types, the
expiring resolution-state subset, and the default resolution state. The module imports
nothing. Each tuple is assembled from the per-value constants, so a value and its
tuple entry cannot drift inside the module. The tuple order follows the declaration
order of `agent/memory/enums.py`; the pins live in `tests/db`.
"""

# Event types, in the EventType declaration order.
EVENT_TYPE_FAILURE: str = "failure"
EVENT_TYPE_RESOLUTION: str = "resolution"
EVENT_TYPE_REVIEW_FINDING: str = "review_finding"
EVENT_TYPE_INVESTIGATION_RESULT: str = "investigation_result"
EVENT_TYPE_WORK_RESULT: str = "work_result"
EVENT_TYPE_DECISION_HISTORY: str = "decision_history"

# Resolution states, in the ResolutionState declaration order.
RESOLUTION_STATE_UNRESOLVED: str = "unresolved"
RESOLUTION_STATE_RESOLVED: str = "resolved"
RESOLUTION_STATE_VERIFIED: str = "verified"

# Relation types, in the RelationType declaration order.
RELATION_TYPE_DUPLICATE_OF: str = "duplicate_of"
RELATION_TYPE_RESOLUTION_OF: str = "resolution_of"
RELATION_TYPE_EVIDENCE_OF: str = "evidence_of"

# The default resolution state is the unresolved member.
RESOLUTION_STATE_DEFAULT: str = RESOLUTION_STATE_UNRESOLVED

EVENT_TYPE_VALUES: tuple[str, ...] = (
    EVENT_TYPE_FAILURE,
    EVENT_TYPE_RESOLUTION,
    EVENT_TYPE_REVIEW_FINDING,
    EVENT_TYPE_INVESTIGATION_RESULT,
    EVENT_TYPE_WORK_RESULT,
    EVENT_TYPE_DECISION_HISTORY,
)
RESOLUTION_STATE_VALUES: tuple[str, ...] = (
    RESOLUTION_STATE_UNRESOLVED,
    RESOLUTION_STATE_RESOLVED,
    RESOLUTION_STATE_VERIFIED,
)
RELATION_TYPE_VALUES: tuple[str, ...] = (
    RELATION_TYPE_DUPLICATE_OF,
    RELATION_TYPE_RESOLUTION_OF,
    RELATION_TYPE_EVIDENCE_OF,
)
# The event types that have a resolution state. Only these are subject to the state rule;
# the other types record something that happened and are never resolved.
STATEFUL_EVENT_TYPES: tuple[str, ...] = (EVENT_TYPE_FAILURE,)

# The expiring subset is its own tuple: the state-rule semantics stay in the caller
# (`db/episodic_retention.py`), and its relation to the default state is pinned in tests.
EXPIRING_RESOLUTION_STATES: tuple[str, ...] = (
    RESOLUTION_STATE_RESOLVED,
    RESOLUTION_STATE_VERIFIED,
)
