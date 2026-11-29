"""tests/test_eventbus_config.py
EventBusConfig dataclass validation tests.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from eventbus.config import EventBusConfig, load_config

from tests.eventbus.eventbus_helpers import current_principals


def test_invalid_port_too_low() -> None:
    with pytest.raises(ValueError, match="port must be 1024-65535"):
        EventBusConfig(
            port=0,
            db_path="",
            storage_dir="",
            deadletter_dir="",
            max_retry=3,
            auth_token="test-token",
        )


def test_invalid_port_too_high() -> None:
    with pytest.raises(ValueError, match="port must be 1024-65535"):
        EventBusConfig(
            port=70000,
            db_path="",
            storage_dir="",
            deadletter_dir="",
            max_retry=3,
            auth_token="test-token",
        )


def test_invalid_max_retry_zero() -> None:
    with pytest.raises(ValueError, match="max_retry must be >= 1"):
        EventBusConfig(
            port=8015,
            db_path="",
            storage_dir="",
            deadletter_dir="",
            max_retry=0,
            auth_token="test-token",
        )


def test_valid_config_with_host_field() -> None:
    cfg = EventBusConfig(
        port=8015,
        db_path="/tmp/eventbus.sqlite",
        storage_dir="/tmp/storage",
        deadletter_dir="/tmp/deadletter",
        max_retry=3,
        auth_token="test-token",
    )
    assert cfg.port == 8015
    assert cfg.host == "127.0.0.1"


def test_load_config_rejects_stray_poll_interval_ms(tmp_path: Path) -> None:
    toml_path = tmp_path / "eventbus.toml"
    toml_path.write_text(
        "port = 8015\n"
        'db_path = "/tmp/e.sqlite"\n'
        'storage_dir = "/tmp/storage"\n'
        'deadletter_dir = "/tmp/deadletter"\n'
        "max_retry = 3\n"
        'auth_token = "test-token"\n'
        "poll_interval_ms = 1000\n"
    )
    with pytest.raises(ValueError, match="unknown key"):
        load_config(toml_path)


def test_load_config_rejects_stray_offset_checkpoint_interval(tmp_path: Path) -> None:
    toml_path = tmp_path / "eventbus.toml"
    toml_path.write_text(
        "port = 8015\n"
        'db_path = "/tmp/e.sqlite"\n'
        'storage_dir = "/tmp/storage"\n'
        'deadletter_dir = "/tmp/deadletter"\n'
        "max_retry = 3\n"
        'auth_token = "test-token"\n'
        "offset_checkpoint_interval = 30\n"
    )
    with pytest.raises(ValueError, match="unknown key"):
        load_config(toml_path)


def test_load_config_accepts_sse_idle_timeout(tmp_path: Path) -> None:
    """sse_idle_timeout is accepted as a known config key."""
    toml_path = tmp_path / "eventbus.toml"
    toml_path.write_text(
        "port = 8015\n"
        'db_path = "/tmp/e.sqlite"\n'
        'storage_dir = "/tmp/storage"\n'
        'deadletter_dir = "/tmp/deadletter"\n'
        "max_retry = 3\n"
        'auth_token = "test-token"\n'
        'consumer_token = "consumer-test-token"\n'
        "sse_idle_timeout = 60.0\n"
    )
    cfg = load_config(toml_path)
    assert cfg.sse_idle_timeout == 60.0


def test_load_config_rejects_both_stray_keys(tmp_path: Path) -> None:
    toml_path = tmp_path / "eventbus.toml"
    toml_path.write_text(
        "port = 8015\n"
        'db_path = "/tmp/e.sqlite"\n'
        'storage_dir = "/tmp/storage"\n'
        'deadletter_dir = "/tmp/deadletter"\n'
        "max_retry = 3\n"
        'auth_token = "test-token"\n'
        "poll_interval_ms = 1000\n"
        "offset_checkpoint_interval = 30\n"
    )
    with pytest.raises(ValueError) as exc_info:
        load_config(toml_path)
    assert "poll_interval_ms" in str(exc_info.value)
    assert "offset_checkpoint_interval" in str(exc_info.value)


def test_load_config_succeeds_without_stray_keys(tmp_path: Path) -> None:
    toml_path = tmp_path / "eventbus.toml"
    toml_path.write_text(
        "port = 8015\n"
        'db_path = "/tmp/e.sqlite"\n'
        'storage_dir = "/tmp/storage"\n'
        'deadletter_dir = "/tmp/deadletter"\n'
        "max_retry = 3\n"
        'host = "127.0.0.1"\n'
        'auth_token = "test-token"\n'
        'admin_token = "test-token"\n'
    )
    cfg = load_config(toml_path)
    assert cfg.port == 8015
    assert cfg.auth_token == "test-token"


def test_load_config_call_sites_pass_get_config_path() -> None:
    """Both call sites in eventbus/app.py must pass get_config_path()'s return value to load_config()."""
    import inspect

    import eventbus.app as eb_app

    source = inspect.getsource(eb_app)
    # Find all occurrences of load_config( — each must be followed by get_config_path()
    idx = 0
    count = 0
    while True:
        pos = source.find("load_config(", idx)
        if pos == -1:
            break
        count += 1
        # Extract the argument portion after "load_config("
        paren_start = pos + len("load_config(")
        depth = 1
        i = paren_start
        while i < len(source) and depth > 0:
            if source[i] == "(":
                depth += 1
            elif source[i] == ")":
                depth -= 1
            i += 1
        arg_text = source[paren_start : i - 1].strip()
        assert "get_config_path()" in arg_text, (
            f"Call site {count} does not pass get_config_path(): '{arg_text}'"
        )
        idx = i

    assert count >= 2, f"Expected at least 2 load_config() calls, found {count}"


def test_non_loopback_host_raises_value_error() -> None:
    """ADR-006 INV-15: EventBusConfig rejects a non-loopback host at configuration validation."""
    # IPv4 non-loopback
    with pytest.raises(ValueError, match="non-loopback"):
        EventBusConfig(
            port=8015,
            db_path="/tmp/test.db",
            storage_dir="/tmp/storage",
            deadletter_dir="/tmp/deadletter",
            max_retry=3,
            host="0.0.0.0",
            auth_token="test-token",
        )

    # IPv6 non-loopback
    with pytest.raises(ValueError, match="non-loopback"):
        EventBusConfig(
            port=8015,
            db_path="/tmp/test.db",
            storage_dir="/tmp/storage",
            deadletter_dir="/tmp/deadletter",
            max_retry=3,
            host="::ffff:192.168.1.1",
            auth_token="test-token",
        )


def test_load_config_rejects_unknown_key(tmp_path: Path) -> None:
    """ADR-013 INV-04: load_config() raises ValueError for unknown TOML keys."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
unknown_key = "should-be-rejected"
""")
    with pytest.raises(ValueError, match="unknown key"):
        load_config(config_file)


def test_load_config_rejects_removed_offsets_dir_key(tmp_path: Path) -> None:
    """ADR-013 INV-04: a configuration that still carries offsets_dir is rejected as an unknown key."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
offsets_dir = "/opt/llm/offsets"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
""")
    with pytest.raises(ValueError, match="unknown key.*offsets_dir"):
        load_config(config_file)


def test_load_config_accepts_new_optional_keys(tmp_path: Path) -> None:
    """load_config() should accept the three new threshold keys and use them."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
admin_token = "test-token"
slow_consumer_threshold = 200
subscriber_queue_maxsize = 2000
backlog_health_threshold = 1000
""")
    cfg = load_config(config_file)
    assert cfg.slow_consumer_threshold == 200
    assert cfg.subscriber_queue_maxsize == 2000
    assert cfg.backlog_health_threshold == 1000


def test_load_config_rejects_wrong_type(tmp_path: Path) -> None:
    """ADR-013 INV-04: load_config() raises ValueError for wrong-type keys."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = "not-an-int"
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
""")
    with pytest.raises(ValueError, match="type"):
        load_config(config_file)


def test_load_config_rejects_empty_auth_token(tmp_path: Path) -> None:
    """load_config() raises ValueError for an empty auth_token."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = ""
""")
    with pytest.raises(ValueError, match="auth_token"):
        load_config(config_file)


def test_load_config_succeeds_with_auth_token_only(tmp_path: Path) -> None:
    """load_config() accepts a configuration with only auth_token (no per-role token required)."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
""")
    cfg = load_config(config_file)
    assert cfg.auth_token == "test-token"


def test_valid_threshold_configuration() -> None:
    """Valid thresholds should not raise during initialization."""
    cfg = EventBusConfig(
        port=8015,
        db_path="/tmp/eventbus.sqlite",
        storage_dir="/tmp/storage",
        deadletter_dir="/tmp/deadletter",
        max_retry=3,
        auth_token="test-token",
        slow_consumer_threshold=100,
        subscriber_queue_maxsize=1000,
        backlog_health_threshold=500,
    )
    assert cfg.slow_consumer_threshold == 100
    assert cfg.subscriber_queue_maxsize == 1000
    assert cfg.backlog_health_threshold == 500


def test_slow_consumer_threshold_equal_to_maxsize_raises() -> None:
    """slow_consumer_threshold must be strictly less than subscriber_queue_maxsize."""
    with pytest.raises(ValueError, match="slow_consumer_threshold"):
        EventBusConfig(
            port=8015,
            db_path="/tmp/eventbus.sqlite",
            storage_dir="/tmp/storage",
            deadletter_dir="/tmp/deadletter",
            max_retry=3,
            auth_token="test-token",
            slow_consumer_threshold=1000,
            subscriber_queue_maxsize=1000,
            backlog_health_threshold=500,
        )


def test_cross_field_validation_sse_idle_timeout_less_than_heartbeat_interval() -> None:
    """Cross-field validation between sse_idle_timeout and sse_heartbeat_interval."""
    # sse_idle_timeout must be greater than sse_heartbeat_interval
    with pytest.raises(ValueError, match="sse_idle_timeout.*must be greater than"):
        EventBusConfig(
            port=8015,
            db_path="",
            storage_dir="",
            deadletter_dir="",
            max_retry=3,
            auth_token="test-token",
            sse_idle_timeout=30.0,  # Equal to heartbeat interval
            sse_heartbeat_interval=30.0,
        )

    with pytest.raises(ValueError, match="sse_idle_timeout.*must be greater than"):
        EventBusConfig(
            port=8015,
            db_path="",
            storage_dir="",
            deadletter_dir="",
            max_retry=3,
            auth_token="test-token",
            sse_idle_timeout=10.0,  # Less than heartbeat interval
            sse_heartbeat_interval=30.0,
        )


def test_backlog_health_threshold_exceeds_maxsize_raises() -> None:
    """backlog_health_threshold must be <= subscriber_queue_maxsize."""
    with pytest.raises(ValueError, match="backlog_health_threshold"):
        EventBusConfig(
            port=8015,
            db_path="/tmp/eventbus.sqlite",
            storage_dir="/tmp/storage",
            deadletter_dir="/tmp/deadletter",
            max_retry=3,
            auth_token="test-token",
            slow_consumer_threshold=100,
            subscriber_queue_maxsize=1000,
            backlog_health_threshold=1001,
        )


def test_replay_batch_size_default_is_1000() -> None:
    """replay_batch_size defaults to 1000 when not configured."""
    cfg = EventBusConfig(
        port=8015,
        db_path="/tmp/eventbus.sqlite",
        storage_dir="/tmp/storage",
        deadletter_dir="/tmp/deadletter",
        max_retry=3,
        auth_token="test-token",
    )
    assert cfg.replay_batch_size == 1000


def test_subscriber_count_default_is_10() -> None:
    """subscriber_count defaults to 10 when not configured."""
    cfg = EventBusConfig(
        port=8015,
        db_path="/tmp/eventbus.sqlite",
        storage_dir="/tmp/storage",
        deadletter_dir="/tmp/deadletter",
        max_retry=3,
        auth_token="test-token",
    )
    assert cfg.subscriber_count == 10


def test_load_config_rejects_removed_retained_event_count(tmp_path: Path) -> None:
    """retained_event_count was removed (no automatic retention); it is now an unknown key."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
retained_event_count = 10000
""")
    with pytest.raises(ValueError, match="retained_event_count"):
        load_config(config_file)


def test_publish_rate_default_is_100_0() -> None:
    """publish_rate defaults to 100.0 when not configured."""
    cfg = EventBusConfig(
        port=8015,
        db_path="/tmp/eventbus.sqlite",
        storage_dir="/tmp/storage",
        deadletter_dir="/tmp/deadletter",
        max_retry=3,
        auth_token="test-token",
    )
    assert cfg.publish_rate == 100.0


def test_cross_field_slow_consumer_threshold_exceeds_maxsize() -> None:
    """slow_consumer_threshold must be strictly less than subscriber_queue_maxsize (docs/24_eventbus/eventbus_07_configuration-and-operations.md, Configuration Fields)."""
    with pytest.raises(ValueError, match="slow_consumer_threshold"):
        EventBusConfig(
            port=8015,
            db_path="/tmp/eventbus.sqlite",
            storage_dir="/tmp/storage",
            deadletter_dir="/tmp/deadletter",
            max_retry=3,
            auth_token="test-token",
            slow_consumer_threshold=1000,
            subscriber_queue_maxsize=1000,
            backlog_health_threshold=500,
        )


def test_cross_field_backlog_health_threshold_exceeds_maxsize() -> None:
    """backlog_health_threshold must be <= subscriber_queue_maxsize (docs/24_eventbus/eventbus_07_configuration-and-operations.md, Configuration Fields)."""
    with pytest.raises(ValueError, match="backlog_health_threshold"):
        EventBusConfig(
            port=8015,
            db_path="/tmp/eventbus.sqlite",
            storage_dir="/tmp/storage",
            deadletter_dir="/tmp/deadletter",
            max_retry=3,
            auth_token="test-token",
            slow_consumer_threshold=100,
            subscriber_queue_maxsize=1000,
            backlog_health_threshold=1001,
        )


def test_load_config_requires_at_least_one_token(tmp_path: Path) -> None:
    """When auth_token is empty and no per-role tokens are set, it raises ValueError."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = ""
""")
    with pytest.raises(ValueError, match="auth_token"):
        load_config(config_file)


def test_admin_role_exists_in_enum() -> None:
    """Role.ADMIN must exist in the Role enum."""
    from eventbus.auth import Role

    assert hasattr(Role, "ADMIN"), "Role.ADMIN must exist"
    assert Role.ADMIN == "admin", (
        f"Role.ADMIN value must be 'admin', got {Role.ADMIN!r}"
    )


def test_admin_token_grants_control_plane_roles_only() -> None:
    """ADR-013: admin_token holds only the Operator, Monitoring, and Admin roles (no Consumer or Publisher role)."""
    from eventbus.auth import (
        Principal,
        Role,
        build_and_publish_generation,
    )

    cfg = EventBusConfig(
        port=8015,
        db_path="/tmp/eventbus.sqlite",
        storage_dir="/tmp/storage",
        deadletter_dir="/tmp/deadletter",
        max_retry=3,
        auth_token="shared-token",
        admin_token="admin-token",
    )

    build_and_publish_generation(cfg)

    assert "admin-token" in current_principals()
    principal = current_principals()["admin-token"]
    assert isinstance(principal, Principal)
    assert set(principal.roles) == {Role.OPERATOR, Role.MONITORING, Role.ADMIN}


def test_publisher_only_deployment_succeeds(tmp_path: Path) -> None:
    """Publisher-only deployment (only publisher_token + auth_token) is allowed."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-auth-token"
publisher_token = "test-publisher-token"
""")
    cfg = load_config(config_file)
    assert cfg.publisher_token == "test-publisher-token"
    assert cfg.auth_token == "test-auth-token"


def test_monitoring_only_deployment_succeeds(tmp_path: Path) -> None:
    """Monitoring-only deployment (only monitoring_token + auth_token) is allowed."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-auth-token"
monitoring_token = "test-monitoring-token"
""")
    cfg = load_config(config_file)
    assert cfg.monitoring_token == "test-monitoring-token"
    assert cfg.auth_token == "test-auth-token"


def test_load_config_resolves_shared_token_env_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """an "${ENV:...}" auth_token resolves to the variable's value at load time (docs/24_eventbus/eventbus_07_configuration-and-operations.md)."""
    monkeypatch.setenv("EVENTBUS_AUTH_TOKEN", "resolved-shared-token")
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "${ENV:EVENTBUS_AUTH_TOKEN}"
""")
    cfg = load_config(config_file)
    assert cfg.auth_token == "resolved-shared-token"
    assert "${ENV:" not in cfg.auth_token


def test_load_config_shared_token_env_reference_unset_names_the_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """fail-closed: an unset referenced variable stops the load, naming it (docs/24_eventbus/eventbus_07_configuration-and-operations.md)."""
    monkeypatch.delenv("EVENTBUS_AUTH_TOKEN", raising=False)
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "${ENV:EVENTBUS_AUTH_TOKEN}"
""")
    with pytest.raises(ValueError, match="EVENTBUS_AUTH_TOKEN"):
        load_config(config_file)


def test_load_config_shared_token_env_reference_empty_hits_required_token_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """an empty referenced value falls through to the required-token check (docs/24_eventbus/eventbus_07_configuration-and-operations.md)."""
    monkeypatch.setenv("EVENTBUS_AUTH_TOKEN", "")
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "${ENV:EVENTBUS_AUTH_TOKEN}"
""")
    with pytest.raises(ValueError, match="auth_token is required but not configured"):
        load_config(config_file)


def test_load_config_resolves_per_role_token_env_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """the resolution applies to the per-role token keys as well (docs/24_eventbus/eventbus_07_configuration-and-operations.md)."""
    monkeypatch.setenv("EVENTBUS_MONITORING_TOKEN", "resolved-monitoring-token")
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-auth-token"
monitoring_token = "${ENV:EVENTBUS_MONITORING_TOKEN}"
""")
    cfg = load_config(config_file)
    assert cfg.monitoring_token == "resolved-monitoring-token"


def test_load_config_per_role_token_env_reference_unset_names_the_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """fail-closed: an unset per-role reference names its own variable (docs/24_eventbus/eventbus_07_configuration-and-operations.md)."""
    monkeypatch.delenv("EVENTBUS_MONITORING_TOKEN", raising=False)
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-auth-token"
monitoring_token = "${ENV:EVENTBUS_MONITORING_TOKEN}"
""")
    with pytest.raises(ValueError, match="EVENTBUS_MONITORING_TOKEN"):
        load_config(config_file)


def test_load_config_keeps_literal_tokens_supported_beside_references(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """literal token configuration keeps working beside a resolved reference."""
    monkeypatch.setenv("EVENTBUS_MONITORING_TOKEN", "resolved-monitoring-token")
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-auth-token"
monitoring_token = "${ENV:EVENTBUS_MONITORING_TOKEN}"
publisher_token = "test-publisher-token"
""")
    cfg = load_config(config_file)
    assert cfg.auth_token == "test-auth-token"
    assert cfg.publisher_token == "test-publisher-token"
    assert cfg.monitoring_token == "resolved-monitoring-token"


def test_load_config_surfaces_authorization_mappings(tmp_path) -> None:
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text(
        "port = 8015\n"
        'db_path = "/tmp/e.sqlite"\n'
        'storage_dir = "/tmp/storage"\n'
        'deadletter_dir = "/tmp/deadletter"\n'
        "max_retry = 3\n"
        'host = "127.0.0.1"\n'
        'auth_token = "test-token"\n'
        'consumer_token = "consumer-token"\n'
        'consumer_authorization = { "svc-a" = [ "orders/*" ] }\n'
    )
    cfg = load_config(config_file)
    assert cfg.consumer_authorization is not None


def test_load_config_normalizes_mapping_types(tmp_path) -> None:
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text(
        "port = 8015\n"
        'db_path = "/tmp/e.sqlite"\n'
        'storage_dir = "/tmp/storage"\n'
        'deadletter_dir = "/tmp/deadletter"\n'
        "max_retry = 3\n"
        'host = "127.0.0.1"\n'
        'auth_token = "test-token"\n'
        'consumer_token = "consumer-token"\n'
        'consumer_authorization = { "svc-a" = [ "orders/*", "inventory/*" ] }\n'
    )
    cfg = load_config(config_file)
    assert cfg.consumer_authorization is not None
    assert all(isinstance(v, list) for v in cfg.consumer_authorization.values())


def test_load_config_rejects_removed_topic_authorization_key(tmp_path) -> None:
    """A config that still carries topic_authorization fails load with the unknown-key error (REQ-002, AC-2)."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text(
        "port = 8015\n"
        'db_path = "/tmp/e.sqlite"\n'
        'storage_dir = "/tmp/storage"\n'
        'deadletter_dir = "/tmp/deadletter"\n'
        "max_retry = 3\n"
        'host = "127.0.0.1"\n'
        'auth_token = "test-token"\n'
        'topic_authorization = { "orders/*" = [ "svc-a" ] }\n'
    )
    with pytest.raises(ValueError, match="unknown key.*topic_authorization"):
        load_config(config_file)


def test_load_config_duplicate_token_via_load_path_raises(tmp_path) -> None:
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text(
        "port = 8015\n"
        'db_path = "/tmp/e.sqlite"\n'
        'storage_dir = "/tmp/storage"\n'
        'deadletter_dir = "/tmp/deadletter"\n'
        "max_retry = 3\n"
        'host = "127.0.0.1"\n'
        'auth_token = "shared-dup"\n'
        'admin_token = "shared-dup"\n'
    )
    cfg = load_config(config_file)
    from eventbus.auth import build_and_publish_generation

    with pytest.raises(ValueError, match="duplicate token") as exc_info:
        build_and_publish_generation(cfg)
    message = str(exc_info.value)
    assert "shared-dup" not in message
    for field in ("auth_token", "admin_token"):
        assert field in message


# -- DLQ outbox retry knobs (dlqbox001) ----------------------------------------


def test_outbox_retry_knobs_defaults() -> None:
    """The outbox retry knobs default to 5 attempts / 30s base / 900s cap."""
    cfg = EventBusConfig(
        port=8015,
        db_path="/tmp/eventbus.sqlite",
        storage_dir="/tmp/storage",
        deadletter_dir="/tmp/deadletter",
        max_retry=3,
        auth_token="test-token",
    )
    assert cfg.outbox_max_attempts == 5
    assert cfg.outbox_backoff_base_seconds == 30
    assert cfg.outbox_backoff_max_seconds == 900


def test_invalid_outbox_max_attempts_zero() -> None:
    with pytest.raises(ValueError, match="outbox_max_attempts must be >= 1"):
        EventBusConfig(
            port=8015,
            db_path="",
            storage_dir="",
            deadletter_dir="",
            max_retry=3,
            auth_token="test-token",
            outbox_max_attempts=0,
        )


def test_invalid_outbox_backoff_base_below_one() -> None:
    with pytest.raises(ValueError, match="outbox_backoff_base_seconds must be >= 1"):
        EventBusConfig(
            port=8015,
            db_path="",
            storage_dir="",
            deadletter_dir="",
            max_retry=3,
            auth_token="test-token",
            outbox_backoff_base_seconds=0,
        )


def test_outbox_backoff_cap_below_base_raises() -> None:
    with pytest.raises(
        ValueError,
        match="outbox_backoff_max_seconds must be >= outbox_backoff_base_seconds",
    ):
        EventBusConfig(
            port=8015,
            db_path="",
            storage_dir="",
            deadletter_dir="",
            max_retry=3,
            auth_token="test-token",
            outbox_backoff_base_seconds=100,
            outbox_backoff_max_seconds=60,
        )


def test_load_config_accepts_outbox_keys(tmp_path: Path) -> None:
    """Explicit outbox retry keys load and reach the config object."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
outbox_max_attempts = 7
outbox_backoff_base_seconds = 45
outbox_backoff_max_seconds = 600
""")
    cfg = load_config(config_file)
    assert cfg.outbox_max_attempts == 7
    assert cfg.outbox_backoff_base_seconds == 45
    assert cfg.outbox_backoff_max_seconds == 600


def test_load_config_outbox_keys_default_when_absent(tmp_path: Path) -> None:
    """A deployed config without the new keys keeps loading with the defaults."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
""")
    cfg = load_config(config_file)
    assert cfg.outbox_max_attempts == 5
    assert cfg.outbox_backoff_base_seconds == 30
    assert cfg.outbox_backoff_max_seconds == 900


def test_load_config_rejects_outbox_wrong_type(tmp_path: Path) -> None:
    """Outbox keys are int-typed: a string value fails at load, like every int key."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
outbox_max_attempts = "five"
""")
    with pytest.raises(ValueError, match="type"):
        load_config(config_file)


# Retention configuration (ADR-006 Decision Detail 20; adrr004 procedure 32).

_RETENTION_TOML = """
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
retention_enabled = true
retention_interval_seconds = 1800.0
retention_db_size_warning_mb = 300
retention_db_size_critical_mb = 1200
retention_wal_size_warning_mb = 70
retention_wal_size_critical_mb = 280
retention_free_disk_warning_mb = 600
retention_free_disk_critical_mb = 200
retention_purge_lag_warning_seconds = 43200.0
retention_purge_lag_critical_seconds = 302400.0
"""


def _retention_config(**overrides: object) -> EventBusConfig:
    """A valid base config with optional retention-field overrides."""
    kwargs: dict[str, object] = {
        "port": 8015,
        "db_path": "",
        "storage_dir": "",
        "deadletter_dir": "",
        "max_retry": 3,
        "auth_token": "test-token",
    }
    kwargs.update(overrides)
    return EventBusConfig(**kwargs)  # type: ignore[arg-type]  # — kwargs is a heterogeneous dict assembled for the test


def test_retention_fields_defaults() -> None:
    """Every retention field carries its documented default when unset."""
    cfg = _retention_config()
    assert cfg.retention_enabled is False
    assert cfg.retention_interval_seconds == 3600.0
    assert cfg.retention_db_size_warning_mb == 256
    assert cfg.retention_db_size_critical_mb == 1024
    assert cfg.retention_wal_size_warning_mb == 64
    assert cfg.retention_wal_size_critical_mb == 256
    assert cfg.retention_free_disk_warning_mb == 512
    assert cfg.retention_free_disk_critical_mb == 128
    assert cfg.retention_purge_lag_warning_seconds == 86400.0
    assert cfg.retention_purge_lag_critical_seconds == 604800.0


def test_retention_enabled_default_is_false(tmp_path: Path) -> None:
    """A deployed TOML with no retention key cannot purge: the flag defaults to false."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text("""
port = 8015
db_path = "/opt/llm/db/eventbus.sqlite"
storage_dir = "/opt/llm/storage"
deadletter_dir = "/opt/llm/deadletter"
max_retry = 3
host = "127.0.0.1"
auth_token = "test-token"
""")
    cfg = load_config(config_file)
    assert cfg.retention_enabled is False


def test_retention_interval_zero_or_negative_raises() -> None:
    with pytest.raises(ValueError, match="retention_interval_seconds must be > 0"):
        _retention_config(retention_interval_seconds=0)
    with pytest.raises(ValueError, match="retention_interval_seconds must be > 0"):
        _retention_config(retention_interval_seconds=-1.0)


def test_retention_thresholds_zero_or_negative_raise() -> None:
    """Every retention threshold must be > 0; the failure names the field."""
    for name, bad in (
        ("retention_db_size_warning_mb", 0),
        ("retention_db_size_critical_mb", -1),
        ("retention_wal_size_warning_mb", 0),
        ("retention_wal_size_critical_mb", -1),
        ("retention_free_disk_warning_mb", 0),
        ("retention_free_disk_critical_mb", -1),
        ("retention_purge_lag_warning_seconds", 0.0),
        ("retention_purge_lag_critical_seconds", -1.0),
    ):
        with pytest.raises(ValueError, match=f"{name} must be > 0"):
            _retention_config(**{name: bad})


def test_retention_db_size_warning_not_below_critical_raises() -> None:
    with pytest.raises(
        ValueError, match="retention_db_size_warning_mb must be less than"
    ):
        _retention_config(
            retention_db_size_warning_mb=1024, retention_db_size_critical_mb=1024
        )
    with pytest.raises(
        ValueError, match="retention_db_size_warning_mb must be less than"
    ):
        _retention_config(
            retention_db_size_warning_mb=2000, retention_db_size_critical_mb=1024
        )


def test_retention_wal_size_warning_not_below_critical_raises() -> None:
    with pytest.raises(
        ValueError, match="retention_wal_size_warning_mb must be less than"
    ):
        _retention_config(
            retention_wal_size_warning_mb=256, retention_wal_size_critical_mb=256
        )
    with pytest.raises(
        ValueError, match="retention_wal_size_warning_mb must be less than"
    ):
        _retention_config(
            retention_wal_size_warning_mb=512, retention_wal_size_critical_mb=256
        )


def test_retention_purge_lag_warning_not_below_critical_raises() -> None:
    with pytest.raises(
        ValueError, match="retention_purge_lag_warning_seconds must be less than"
    ):
        _retention_config(
            retention_purge_lag_warning_seconds=604800.0,
            retention_purge_lag_critical_seconds=604800.0,
        )
    with pytest.raises(
        ValueError, match="retention_purge_lag_warning_seconds must be less than"
    ):
        _retention_config(
            retention_purge_lag_warning_seconds=900000.0,
            retention_purge_lag_critical_seconds=604800.0,
        )


def test_retention_free_disk_warning_not_above_critical_raises() -> None:
    """Low-water pair: less free disk is more severe, so warning must exceed critical."""
    with pytest.raises(
        ValueError, match="retention_free_disk_warning_mb must be greater than"
    ):
        _retention_config(
            retention_free_disk_warning_mb=128, retention_free_disk_critical_mb=128
        )
    with pytest.raises(
        ValueError, match="retention_free_disk_warning_mb must be greater than"
    ):
        _retention_config(
            retention_free_disk_warning_mb=64, retention_free_disk_critical_mb=128
        )


def test_load_config_accepts_retention_keys(tmp_path: Path) -> None:
    """The shipped retention keys load and take effect."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text(_RETENTION_TOML)
    cfg = load_config(config_file)
    assert cfg.retention_enabled is True
    assert cfg.retention_interval_seconds == 1800.0
    assert cfg.retention_db_size_warning_mb == 300
    assert cfg.retention_db_size_critical_mb == 1200
    assert cfg.retention_wal_size_warning_mb == 70
    assert cfg.retention_wal_size_critical_mb == 280
    assert cfg.retention_free_disk_warning_mb == 600
    assert cfg.retention_free_disk_critical_mb == 200
    assert cfg.retention_purge_lag_warning_seconds == 43200.0
    assert cfg.retention_purge_lag_critical_seconds == 302400.0


def test_load_config_rejects_unknown_retention_key(tmp_path: Path) -> None:
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text(_RETENTION_TOML + "retention_db_size_wanring_mb = 300\n")
    with pytest.raises(ValueError, match="unknown key.*retention_db_size_wanring_mb"):
        load_config(config_file)


def test_load_config_rejects_retention_wrong_type(tmp_path: Path) -> None:
    """Retention size keys are int-typed: a string value fails at load."""
    config_file = tmp_path / "eventbus.toml"
    config_file.write_text(
        _RETENTION_TOML.replace(
            "retention_db_size_warning_mb = 300",
            'retention_db_size_warning_mb = "large"',
        )
    )
    with pytest.raises(ValueError, match="type"):
        load_config(config_file)
