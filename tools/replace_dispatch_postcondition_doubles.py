#!/usr/bin/env python3
"""One-shot rewrite for tests/mcp_servers/git/test_git_service_dispatch.py.

Replaces the tuple-shaped `verify_postcondition` doubles with the structured
`PostconditionResult` shape the Stage 7 attribution returns, and repoints the
`WriteOutcomeError` import at `mcp_servers/git/errors.py` (plan
20261211-075616_gitreview002 rows 11). Keep the helper idempotent: re-running
reports zero replacements.
"""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools._atomic_write import atomic_write_text

TARGET = Path("tests/mcp_servers/git/test_git_service_dispatch.py")

OLD_IMPORT = (
    "from mcp_servers.git.git_service import GitService, WriteOutcomeError, build_service\n"
    "from mcp_servers.git.repository_state import RepositoryState\n"
)
NEW_IMPORT = (
    "from mcp_servers.git.errors import GitServiceError, WriteOutcomeError\n"
    "from mcp_servers.git.git_service import GitService, build_service\n"
    "from mcp_servers.git.repository_state import PostconditionResult, RepositoryState\n"
)

OLD_HELPER_ANCHOR = "def _fake_process("
NEW_HELPER = '''def _passed_postcondition() -> PostconditionResult:
    """The pass verdict a `verify_postcondition` double hands back."""
    return PostconditionResult(ok=True)


def _fake_process('''


def main(argv: list[str]) -> int:
    dry_run = "--dry-run" in argv
    original = TARGET.read_text(encoding="utf-8")
    text = original
    replacements = 0

    if OLD_IMPORT in text:
        text = text.replace(OLD_IMPORT, NEW_IMPORT, 1)
        replacements += 1
    # Drop the now-duplicated GitServiceError import if the errors import landed twice.
    text = text.replace(
        "from mcp_servers.git.errors import GitServiceError, WriteOutcomeError\n"
        "from mcp_servers.git.errors import GitServiceError, WriteOutcomeError\n",
        "from mcp_servers.git.errors import GitServiceError, WriteOutcomeError\n",
    )

    if "_passed_postcondition()" not in text:
        text = text.replace(OLD_HELPER_ANCHOR, NEW_HELPER, 1)
        replacements += 1

    tuple_count = text.count('snap.verify_postcondition.return_value = (True, "")')
    text = text.replace(
        'snap.verify_postcondition.return_value = (True, "")',
        "snap.verify_postcondition.return_value = _passed_postcondition()",
    )
    replacements += tuple_count

    if text == TARGET.read_text(encoding="utf-8"):
        print("replacements: 0 (already applied)")
        return 0
    if dry_run:
        print(f"would apply {replacements} replacements to {TARGET}")
        return 0
    atomic_write_text(TARGET, text)
    print(f"replacements: {replacements} (postcondition doubles: {tuple_count})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
