from app.core.config.settings import get_settings


def test_companion_database_default_is_independent(
    monkeypatch,
):
    monkeypatch.delenv(
        "COMPANION_DATABASE_PATH",
        raising=False,
    )
    monkeypatch.delenv(
        "CONVERSATION_DATABASE_PATH",
        raising=False,
    )
    monkeypatch.delenv("MEMORY_DATABASE_PATH", raising=False)
    monkeypatch.delenv("TASK_DATABASE_PATH", raising=False)

    settings = get_settings()

    assert settings.companion_database_path == (
        "data/companion.db"
    )
    assert len(
        {
            settings.task_database_path,
            settings.memory_database_path,
            settings.conversation_database_path,
            settings.companion_database_path,
        }
    ) == 4


def test_companion_database_reads_environment(monkeypatch):
    monkeypatch.setenv(
        "COMPANION_DATABASE_PATH",
        "custom/companion.sqlite",
    )

    assert (
        get_settings().companion_database_path
        == "custom/companion.sqlite"
    )
