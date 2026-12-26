"""scripts/db/archive_dir.py — CLI: print the configured archive directory of the rotating databases.

Used by deploy/init_db.sh through the llmctl binary. This entry point owns
config/agent.toml: it loads the file once and passes typed objects down.
"""

from __future__ import annotations

import sys

from shared.config_loader import ConfigLoader

from db.maintenance import DbMaintenanceConfig
from db.rotation import resolve_archive_dir


def main() -> int:
    """Print the archive directory resolved from config/agent.toml."""
    cfg = ConfigLoader().load("agent.toml")
    sys.stdout.write(f"{resolve_archive_dir(DbMaintenanceConfig.from_mapping(cfg))}\n")
    return 0


if __name__ == "__main__":
    ConfigLoader.restrict_to("agent.toml")
    sys.exit(main())
