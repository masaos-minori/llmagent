"""The compiled binaries must carry the non-Python files their modules read."""

from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.contract

_REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "script", ["build_llmctl_binary.sh", "build_eventbus_binary.sh"]
)
def test_build_script_bundles_the_event_bus_schema(script: str) -> None:
    """eventbus.db_conn and db_tools read schema.sql next to their own module."""
    text = (_REPO_ROOT / "deploy" / script).read_text(encoding="utf-8")

    assert (
        '--include-data-files="${REPO_ROOT}/scripts/eventbus/schema.sql=eventbus/schema.sql"'
        in text
    )
