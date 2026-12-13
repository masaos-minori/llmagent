#!/usr/bin/env python3
"""scripts/mcp_servers/git/git_tools.py

MCP tool schema definitions for git-mcp server (inputSchema format).

Every inputSchema is generated from its request model in `git_models.py`, so the schema a
client discovers at `/v1/tools` is the constraint set the models enforce at call time
(REQ-004): property names, `required`, defaults, and the validation keywords the fields
declare. The static metadata block stays declared per tool because no model carries it.

Import from here:  from mcp_servers.git.git_tools import TOOL_LIST
"""

from __future__ import annotations

from pydantic import BaseModel
from shared.tool_metadata import TOOL_FIELD_SET_VERSION

from mcp_servers.git.git_models import (
    GitAddRequest,
    GitBranchRequest,
    GitCheckoutRequest,
    GitCommitRequest,
    GitDiffRequest,
    GitLogRequest,
    GitPullRequest,
    GitPushRequest,
    GitShowRequest,
    GitStatusRequest,
)
from mcp_servers.models import McpTool
from mcp_servers.request_contract import build_input_schema
from mcp_servers.tool_validators import register_model_validator

TOOL_LIST: list[McpTool] = [
    {
        "name": "git_status",
        "description": "Show the working tree status of a local git repository.",
        "inputSchema": build_input_schema(GitStatusRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
    {
        "name": "git_log",
        "description": "Show commit history. Results capped at max_log_entries (default: 20).",
        "inputSchema": build_input_schema(GitLogRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
    {
        "name": "git_diff",
        "description": "Show diff of working tree, staged changes, or against a commit.",
        "inputSchema": build_input_schema(GitDiffRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
    {
        "name": "git_branch",
        "description": "List all local branches. Current branch is marked with *.",
        "inputSchema": build_input_schema(GitBranchRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
    {
        "name": "git_show",
        "description": "Show the content of a commit (stat + patch). Output capped at 8000 chars.",
        "inputSchema": build_input_schema(GitShowRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": False,
        "agent_safety_tier": "READ_ONLY",
        "side_effect_class": "read_only",
        "retry_policy": "safe_read_retry",
        "reconciliation_policy": "not_required",
        "idempotency_required": False,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
    {
        "name": "git_add",
        "description": "Stage files for commit. Requires read_only=false in config.",
        "inputSchema": build_input_schema(GitAddRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": True,
        "agent_safety_tier": "WRITE_SAFE",
        "side_effect_class": "local_write",
        "retry_policy": "never",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "dry_run",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
    {
        "name": "git_commit",
        "description": "Commit staged changes. Requires read_only=false in config.",
        "inputSchema": build_input_schema(GitCommitRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": True,
        "agent_safety_tier": "WRITE_SAFE",
        "side_effect_class": "local_write",
        "retry_policy": "never",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "dry_run",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
    {
        "name": "git_checkout",
        "description": "Switch or create a branch. Requires read_only=false in config.",
        "inputSchema": build_input_schema(GitCheckoutRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": True,
        "agent_safety_tier": "WRITE_DANGEROUS",
        "side_effect_class": "local_write",
        "retry_policy": "never",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "dry_run",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
    {
        "name": "git_pull",
        "description": "Fetch from the authorized remote and fast-forward the branch only; ambient pull strategy is bypassed. Requires read_only=false in config.",
        "inputSchema": build_input_schema(GitPullRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": True,
        "agent_safety_tier": "WRITE_DANGEROUS",
        "side_effect_class": "local_write",
        "retry_policy": "never",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "none",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
    {
        "name": "git_push",
        "description": "Push branch to remote. Requires read_only=false in config.",
        "inputSchema": build_input_schema(GitPushRequest),
        "status": "production",
        "config_dependent": True,
        "is_write": True,
        "agent_safety_tier": "WRITE_DANGEROUS",
        "side_effect_class": "local_write",
        "retry_policy": "never",
        "reconciliation_policy": "local_state",
        "idempotency_required": True,
        "preview_capability": "dry_run",
        "policy_version": TOOL_FIELD_SET_VERSION,
        "requires_serial": False,
        "resource_scope_kind": "git_repo",
        "resource_scope_keys": {"repo_path": "path"},
    },
]

# Name-to-model mapping: the single source that build_input_schema() above already
# uses, now also registered so CallToolRequest.validate_args() enforces the same
# contract on the wire for these names (REQ-001). The table keeps each name explicit
# instead of deriving it from the class name, so a renamed model cannot register the
# wrong key.
_MODELS: dict[str, type[BaseModel]] = {
    "git_status": GitStatusRequest,
    "git_log": GitLogRequest,
    "git_diff": GitDiffRequest,
    "git_branch": GitBranchRequest,
    "git_show": GitShowRequest,
    "git_add": GitAddRequest,
    "git_commit": GitCommitRequest,
    "git_checkout": GitCheckoutRequest,
    "git_pull": GitPullRequest,
    "git_push": GitPushRequest,
}

# Import-time registration: git_server imports this module at startup, so the
# registry is populated before the first request is served.
for _name, _model in _MODELS.items():
    register_model_validator(_name, _model)
