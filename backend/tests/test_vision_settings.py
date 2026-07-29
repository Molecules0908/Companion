from app.core.config.settings import get_settings


def test_vision_database_default_is_independent(monkeypatch):
    for name in (
        "VISION_DATABASE_PATH",
        "COMPANION_DATABASE_PATH",
        "CONVERSATION_DATABASE_PATH",
        "MEMORY_DATABASE_PATH",
        "TASK_DATABASE_PATH",
    ):
        monkeypatch.delenv(name, raising=False)

    settings = get_settings()

    assert settings.vision_database_path == "data/vision.db"
    assert len(
        {
            settings.task_database_path,
            settings.memory_database_path,
            settings.conversation_database_path,
            settings.companion_database_path,
            settings.vision_database_path,
        }
    ) == 5


def test_vision_database_reads_environment(monkeypatch):
    monkeypatch.setenv(
        "VISION_DATABASE_PATH",
        "custom/vision.sqlite",
    )

    assert (
        get_settings().vision_database_path
        == "custom/vision.sqlite"
    )
