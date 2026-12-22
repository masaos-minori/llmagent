"""tests/mcp_servers/test_server_log_paths.py
Characterization table: each MCP server module names itself and its log file.
"""

import importlib
import logging
import os
from pathlib import Path

import pytest

from tests.mcp_servers._server_inventory import (
    assert_table_covers_inventory,
    server_modules,
)

pytestmark = pytest.mark.characterization

# Pinned characterization data: module -> (SERVER_NAME, log file name). It stays literal and
# is keyed by module; the module list itself comes from the shared server inventory.
_LOG_NAMES = {
    "mcp_servers.shell.shell_server": ("shell-mcp", "shell-mcp.log"),
    "mcp_servers.mdq.mdq_server": ("mdq-mcp", "mdq-mcp.log"),
    "mcp_servers.git.git_server": ("git-mcp", "git-mcp.log"),
    "mcp_servers.github.github_server": ("github-mcp", "github-mcp.log"),
    "mcp_servers.cicd.cicd_server": ("cicd-mcp", "cicd-mcp.log"),
    "mcp_servers.rag_pipeline.rag_pipeline_server": ("rag-pipeline-mcp", "rag-mcp.log"),
    "mcp_servers.file.read_server": ("file-read-mcp", "file-read-mcp.log"),
    "mcp_servers.file.write_server": ("file-write-mcp", "file-write-mcp.log"),
    "mcp_servers.file.delete_server": ("file-delete-mcp", "file-delete-mcp.log"),
    "mcp_servers.web_search.web_search_server": (
        "web-search-mcp",
        "web-search-mcp.log",
    ),
}


def test_server_modules_name_their_log_files() -> None:
    log_dir = Path(os.environ["LLMAGENT_LOG_DIR"])
    for module_path in server_modules():
        expected_name, expected_file = _LOG_NAMES[module_path]
        module = importlib.import_module(module_path)
        assert module.SERVER_NAME == expected_name, module_path
        if expected_name == "rag-pipeline-mcp":
            assert module.SERVER_LOG_STEM == "rag-mcp", module_path
        handler = next(
            h
            for h in module.logger._logger.handlers
            if isinstance(h, logging.FileHandler)
        )
        assert Path(handler.baseFilename) == log_dir / expected_file, module_path


def test_log_name_table_covers_every_server() -> None:
    assert_table_covers_inventory(_LOG_NAMES, "_LOG_NAMES")
