from app.core.config.settings import get_settings


def test_settings_uses_default_memory_database_path(monkeypatch):
    monkeypatch.delenv(
        "MEMORY_DATABASE_PATH",
        raising=False,
    )

    settings = get_settings()

    assert settings.memory_database_path == "data/memory.db"


def test_settings_reads_memory_database_path_from_environment(
    monkeypatch,
):
    monkeypatch.setenv(
        "MEMORY_DATABASE_PATH",
        "custom/memory.db",
    )

    settings = get_settings()

    assert settings.memory_database_path == "custom/memory.db"
