from pathlib import Path

import pytest

from config import Settings, SettingsError, get_settings


def test_optional_sections_default_to_none():
    settings = Settings()

    assert settings.kafka is None
    assert settings.grpc is None
    assert settings.http.timeout == 10.0
    assert settings.http.verify_ssl is True


def test_double_underscore_builds_nested_sections(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("HTTP__TIMEOUT", "2.5")
    monkeypatch.setenv("KAFKA__BOOTSTRAP_SERVERS", "b1:9092,b2:9092")
    monkeypatch.setenv("KAFKA__SECURITY_PROTOCOL", "SASL_SSL")
    monkeypatch.setenv("KAFKA__SASL_MECHANISM", "SCRAM-SHA-512")
    monkeypatch.setenv("KAFKA__SASL_USERNAME", "user")
    monkeypatch.setenv("KAFKA__SASL_PASSWORD", "secret")
    monkeypatch.setenv("GRPC__TARGET", "grpc.example:443")
    monkeypatch.setenv("GRPC__USE_TLS", "true")

    settings = Settings()

    assert settings.http.timeout == 2.5
    assert settings.require_kafka().to_producer_config() == {
        "bootstrap.servers": "b1:9092,b2:9092",
        "security.protocol": "SASL_SSL",
        "sasl.mechanism": "SCRAM-SHA-512",
        "sasl.username": "user",
        "sasl.password": "secret",
        "linger.ms": 5,
        "message.timeout.ms": 30_000,
    }
    assert "secret" not in repr(settings.kafka)
    assert settings.require_grpc().target == "grpc.example:443"
    assert settings.require_grpc().use_tls is True


def test_plaintext_config_has_no_sasl_keys(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("KAFKA__BOOTSTRAP_SERVERS", "localhost:9092")

    config = Settings().require_kafka().to_librdkafka_config()

    assert config == {"bootstrap.servers": "localhost:9092", "security.protocol": "PLAINTEXT"}


def test_require_names_the_missing_variable():
    settings = Settings()

    with pytest.raises(SettingsError, match="KAFKA__BOOTSTRAP_SERVERS"):
        settings.require_kafka()
    with pytest.raises(SettingsError, match="GRPC__TARGET"):
        settings.require_grpc()


def test_unknown_env_file_keys_are_ignored(tmp_path: Path):
    # The autouse fixture makes tmp_path the working directory, so this is the .env that Settings() reads.
    (tmp_path / ".env").write_text(
        "HTTP_TARGET.HOST=http://old-style\nKAFKA.HOST=old\nGRPC__TARGET=h:1\n",
        encoding="utf-8",
    )

    settings = Settings()

    assert settings.kafka is None
    assert settings.require_grpc().target == "h:1"


def test_get_settings_is_cached(monkeypatch: pytest.MonkeyPatch):
    first = get_settings()
    monkeypatch.setenv("GRPC__TARGET", "late:1")

    assert get_settings() is first
    get_settings.cache_clear()
    assert get_settings().grpc is not None
