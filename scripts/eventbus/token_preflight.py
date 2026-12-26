"""scripts/eventbus/token_preflight.py — CLI: preflight the Event Bus token map before the service is launched.

Builds the authorization generation exactly as the app lifespan does
(load_config, then build_and_publish_generation) and verifies that every configured
token resolves to a principal with a matching fingerprint. Exit 0 when the map is
consistent; otherwise a one-line reason goes to stderr and the exit code is 1.
Used by deploy/load_env.sh through the llmctl binary.
"""

from __future__ import annotations

import sys

from eventbus import auth
from eventbus.config import EventBusConfig, get_config_path, load_config

_TOKEN_FIELDS = (
    "auth_token",
    "admin_token",
    "monitoring_token",
    "operator_token",
    "publisher_token",
    "consumer_token",
)


def find_problem(config: EventBusConfig) -> str | None:
    """Return a description of the first inconsistent token, or None."""
    auth.build_and_publish_generation(config)
    generation = auth.current_generation()
    principals = generation.principals if generation is not None else {}
    named: list[tuple[str, str]] = [
        (f"config field '{field}'", getattr(config, field, ""))
        for field in _TOKEN_FIELDS
    ]
    named += [
        (f"consumer_tokens.{consumer_id}", token)
        for consumer_id, token in config.consumer_tokens.items()
    ]
    for label, token in named:
        if not token:
            continue
        principal = principals.get(token)
        if principal is None:
            return f"token for {label} is absent from the token map"
        if principal.token_fingerprint != auth._derive_token_fingerprint(token):
            return f"token fingerprint mismatch for {label}"
    return None


def main() -> int:
    """Run the preflight against the configured Event Bus file."""
    problem = find_problem(load_config(get_config_path()))
    if problem is not None:
        sys.stderr.write(f"{problem}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
