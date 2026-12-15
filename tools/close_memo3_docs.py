#!/usr/bin/env python3
"""tools/close_memo3_docs.py - Close the doc-procedure rows for the current memo3 batch.

Runs `tools/manage_workitem_stage.py set-status` for the four documentation procedures
of Plan mcprev006, writing the per-step execution notes recorded during the run:
step 1 names the corrected sentence, step 2 records the gate results including the
pre-existing `source_missing` false positives verified identical at HEAD (backticked
URL-path citations that are not file references). Reuses the existing batch tooling;
this script only encodes the per-file notes so the repeated close does not retype them.

Usage: python tools/close_memo3_docs.py [--dry-run]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAMP = "20261215-192000"

NOTES: dict[str, dict[str, str]] = {
    "20261215-101723_03_docs_22_mcp_mcp_06_06_end-to-end-tool-call-tracing.md.md": {
        "1": "sentence now names generation in tool_preparation._new_logical_call_id and reading in tool_call_identity._logical_call_id; verified with rg in the same pass",
        "2": "check_docstrings.py OK; detect_stale_references reports one pre-existing source_missing false positive (/mcp status, a backticked URL-path citation, verified identical at HEAD), recorded per the owner-confirmed policy",
    },
    "20261215-101723_04_docs_23_agent_agent_06_01_tool-execution-and-approval-execution.md.md": {
        "1": "sentence now names generation in tool_preparation._new_logical_call_id and reading in tool_call_identity._logical_call_id; verified with rg in the same pass",
        "2": "check_docstrings.py OK; detect_stale_references no findings",
    },
    "20261215-101723_05_docs_22_mcp_mcp_03_03_transport-and-health.md.md": {
        "1": "sentence now names generation in tool_preparation._new_logical_call_id and reading in tool_call_identity._logical_call_id; verified with rg in the same pass",
        "2": "check_docstrings.py OK; detect_stale_references reports one pre-existing source_missing false positive (/v1/call_tool, a backticked URL-path citation, verified identical at HEAD), recorded per the owner-confirmed policy",
    },
    "20261215-101723_06_docs_41_db_db_09_mcp_dedup_and_execution_snapshot.md.md": {
        "1": "sentence now names generation in tool_preparation._new_logical_call_id and reading in tool_call_identity._logical_call_id; verified with rg in the same pass",
        "2": "check_docstrings.py OK; detect_stale_references reports one pre-existing source_missing false positive (/opt/llm/db, a backticked path citation, verified identical at HEAD), recorded per the owner-confirmed policy",
    },
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    failed = 0
    for name, notes in NOTES.items():
        path = ROOT / "implementations" / name
        cmd = [
            sys.executable,
            str(ROOT / "tools/manage_workitem_stage.py"),
            "set-status",
            "implementation-procedure",
            str(path),
            "Completed",
            "--started",
            STAMP,
            "--completed",
            "20261215",
        ]
        for step, note in notes.items():
            cmd += ["--note", f"{step}:{note}"]
        if args.dry_run:
            cmd.append("--dry-run")
        result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        print(f"--- {name}")
        print(result.stdout.strip() or result.stderr.strip())
        if result.returncode != 0:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
