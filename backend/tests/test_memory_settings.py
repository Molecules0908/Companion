from app.core.config.settings import get_settings


def test_memory_database_path_defaults_independently(
    monkeypatch,
):
    monkeypatch.delenv("MEMORY_DATABASE_PATH", raising=False)
    monkeypatch.delenv("TASK_DATABASE_PATH", raising=False)

    settings = get_settings()

    assert settings.memory_database_path == "data/memory.db"
    assert settings.task_database_path == "data/task.db"
    assert (
        settings.memory_database_path
        != settings.task_database_path
    )


def test_memory_database_path_reads_environment(monkeypatch):
    monkeypatch.setenv(
        "MEMORY_DATABASE_PATH",
        "custom/memory.sqlite",
    )

    assert (
        get_settings().memory_database_path
        == "custom/memory.sqlite"
    )
