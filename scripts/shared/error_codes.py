#!/usr/bin/env python3
"""scripts/shared/error_codes.py — Closed error-code vocabulary, stage sets, and the outcome rule.

The vocabulary names the codes a tool call can end in. It lives in `shared` because the
shared DTO and the transport parser must validate a reported code against the same set the
audit registry validates against, and `shared` cannot import `audit_store`
(`skills/DESIGN.md` Import layer contract), so the registry derives the set from here, the
same pattern `WRITE_OUTCOME_VALUES` uses (`scripts/audit_store/events.py:32,58`). A
per-server module is a subset of this set (`scripts/mcp_servers/mdq/mdq_error_codes.py:34`).

The reason-code table is here for the same reason: the boundary that records a failed call reads
the vocabulary module, not a per-server module, so the `agent-mcp-config-models` contract stays
kept (owner decision on 2026-12-08). A per-server module keeps only the class checks its own
exceptions need, and reads the table from here.

Policy only: no I/O, no state, no validation, and no import of a higher layer.

Import from here:  from shared.error_codes import ERROR_CODES, derive_audit_outcome
"""

from __future__ import annotations

from typing import Final

from shared.security.result_dto import (
    REASON_CONTRACT_ENTRY_MISSING,
    REASON_CWD_NOT_VALIDATED,
    REASON_DUPLICATE_BASENAME,
    REASON_IDENTITY_NOT_APPLIED,
    REASON_NULL_OR_CONTROL_CHARACTER,
    REASON_PATH_OUT_OF_BOUNDARY,
    REASON_TOKEN_FORM_UNSUPPORTED,
    REASON_VECTOR_INVALID,
)

# Frozen union of the live error codes enumerated from scripts/ emitters on 2026-12-03
# (tool_audit, eventbus, dispatch, dedup_gate, shared transport, mdq_error_codes.py,
# web_search, cicd) plus the contract's own values. The web_search http_<category> family
# is fixed to its documented categories.
ERROR_CODES: frozenset[str] = frozenset(
    {
        "authorization_error",
        "conflict",
        "consistency_error",
        "database_unavailable",
        "dedup_in_progress",
        "dedup_store_error",
        "dedup_unreplayable",
        "denied",
        "dispatch_error",
        "fetch_error",
        "http_client_error",
        "http_other",
        "http_rate_limited",
        "http_redirect",
        "http_server_error",
        "idempotency_key_required",
        "idempotency_key_reused",
        "invalid_tool_name",
        "network_error",
        "not_found",
        "parse_error",
        "provider_error",
        "rate_limit",
        "routing",
        # Registered by the MCP vocabulary consumers (Plan rows 26, 29): `timeout` is the code
        # mdq resolves from a cause and web_search classifies from its own subclass.
        "timeout",
        "tool",
        "tool_disabled",
        "transport",
        "unexpected_error",
        "unknown_tool",
        "unsupported_content",
        "upstream_error",
        "validation_error",
        # The shell execution codes plan shellmcp002 adds (REQ-009). The refusal codes are
        # decided before the process spawns; the failure codes after it.
        "command_not_allowed",
        "argument_shape_not_allowed",
        "cwd_not_allowed",
        "environment_not_allowed",
        "sandbox_unavailable",
        "execution_user_unavailable",
        "termination_unconfirmed",
        "resource_limit_exceeded",
        "spawn_failed",
        "nonzero_exit",
        "audit_persist_failed",
        # Registered by plan shellmcp003 row 1 (REQ-009): the code the shell call boundary reports
        # when the Writer cannot be reached at append time. `audit_persist_failed` answers the
        # other question, whether the call's work landed while its record did not.
        "audit_unavailable",
        # Registered by plan gitreview006 row 1 (REQ-005): the Git condition codes the sibling
        # Git MCP plans read. `non_fast_forward` is named at plan 001's request because its
        # format_output row emits it and that plan cannot register codes in this file. The two
        # Stage 7 attribution codes are the subset plan 20261211-075616_gitreview002 row 3
        # (REQ-002) reads at the attribution point; the closed-set owner registers the whole
        # Git enumeration, including the two the attribution batch reads.
        "path_not_allowed",
        "remote_not_allowed",
        "refspec_not_allowed",
        "protected_branch_denied",
        "dirty_worktree_denied",
        "detached_head_denied",
        "read_only_denied",
        "postcondition_unverifiable",
        "postcondition_mismatch",
        "non_fast_forward",
    }
)

# The stage sets the derivation rule reads (REQ-011), so the rule reads a set rather than a
# chain of conditionals over individual names. Both are subsets of ERROR_CODES.
PRE_SPAWN_REFUSAL_CODES: frozenset[str] = frozenset(
    {
        "command_not_allowed",
        "argument_shape_not_allowed",
        "cwd_not_allowed",
        "environment_not_allowed",
        "sandbox_unavailable",
        "execution_user_unavailable",
        "denied",
        "idempotency_key_required",
    }
)

POST_SPAWN_FAILURE_CODES: frozenset[str] = frozenset(
    {
        "timeout",
        "termination_unconfirmed",
        "resource_limit_exceeded",
        "spawn_failed",
        "nonzero_exit",
        "audit_persist_failed",
    }
)

# The field the domain exceptions carry the reason code in (`shell_models.py`), stated once
# so the carrier name has one owner (REQ-004).
EXCEPTION_CODE_FIELD: str = "code"

# The field a domain exception names its failed ledger row's value in, for a class whose
# `code` is not a key of the reason-code table below.
EXCEPTION_LEDGER_CODE_FIELD: str = "ledger_code"

UNEXPECTED_ERROR: str = "unexpected_error"

# Keyed by the reason code the exception records (`SECURITY_REASON_CODES`,
# `scripts/shared/security/result_dto.py:59-84`). Only a reason code that names exactly one
# condition is resolved here; the values are members of `ERROR_CODES` above. A reason code that
# names more than one condition, such as `REASON_SYMLINK_ESCAPE`, is named by the caller at the
# decision point, so the table stays total for the codes it names.
REASON_CODE_TO_DOMAIN_CODE: Final[dict[str, str]] = {
    REASON_CONTRACT_ENTRY_MISSING: "command_not_allowed",
    REASON_PATH_OUT_OF_BOUNDARY: "command_not_allowed",
    REASON_DUPLICATE_BASENAME: "command_not_allowed",
    REASON_VECTOR_INVALID: "argument_shape_not_allowed",
    REASON_TOKEN_FORM_UNSUPPORTED: "argument_shape_not_allowed",
    REASON_NULL_OR_CONTROL_CHARACTER: "argument_shape_not_allowed",
    REASON_CWD_NOT_VALIDATED: "cwd_not_allowed",
    REASON_IDENTITY_NOT_APPLIED: "execution_user_unavailable",
}


def code_for_reason_code(reason_code: str) -> str:
    """Return the vocabulary code a reason code names (REQ-009).

    A reason code the table does not name has no single condition to resolve, so the fallback is
    the vocabulary's unclassified code. The table is the only mapping in this layer; the class
    checks that need a per-server exception live in that server's module.
    """
    return REASON_CODE_TO_DOMAIN_CODE.get(reason_code, UNEXPECTED_ERROR)


# The three names the rule can return. They are members of `OUTCOMES` in
# `scripts/audit_store/events.py:54`, which this layer cannot read, so the membership is
# pinned by `tests/shared/test_error_codes.py`.
AUDIT_OUTCOME_OK: str = "ok"
AUDIT_OUTCOME_ERROR: str = "error"
AUDIT_OUTCOME_REJECTED: str = "rejected"


def derive_audit_outcome(code: str, *, failed: bool = False) -> str:
    """Return the audit outcome the closed rule gives for a reported code (REQ-011).

    The code is read first: a pre-spawn refusal returns `rejected`, a post-spawn failure
    returns `error`, a completed call returns `ok`. `failed` is consulted only when no code
    is reported, because an unclassified failure has no code to derive from, so a consumer
    that reports nothing keeps its current behavior.

    The rule reads a code, never a message, so no exception text can enter the outcome
    (AC-5). Both audit writers call this one rule.
    """
    if code in PRE_SPAWN_REFUSAL_CODES:
        return AUDIT_OUTCOME_REJECTED
    if code in POST_SPAWN_FAILURE_CODES:
        return AUDIT_OUTCOME_ERROR
    return AUDIT_OUTCOME_ERROR if failed else AUDIT_OUTCOME_OK
