#!/usr/bin/env python3
"""scripts/mcp_servers/github/github_tools.py — MCP tool schema definitions for the github-mcp server (inputSchema format), combined from the tools_* domain modules."""

from mcp_servers.models import McpTool

from .tools_file import TOOL_LIST as _file_tools
from .tools_issues import TOOL_LIST as _issue_tools
from .tools_pull_requests import TOOL_LIST as _pr_tools
from .tools_repository import TOOL_LIST as _repo_tools

# Canonical export: github_server.py imports TOOL_LIST.
TOOL_LIST: list[McpTool] = _repo_tools + _file_tools + _issue_tools + _pr_tools
