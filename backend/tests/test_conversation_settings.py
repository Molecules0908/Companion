from app.core.config.settings import get_settings


def test_conversation_database_default_is_independent(
    monkeypatch,
):
    monkeypatch.delenv(
        "CONVERSATION_DATABASE_PATH",
        raising=False,
    )
    monkeypatch.delenv("MEMORY_DATABASE_PATH", raising=False)
    monkeypatch.delenv("TASK_DATABASE_PATH", raising=False)

    settings = get_settings()

    assert (
        settings.conversation_database_path
        == "data/conversation.db"
    )
    assert len(
        {
            settings.task_database_path,
            settings.memory_database_path,
            settings.conversation_database_path,
        }
    ) == 3


def test_conversation_database_reads_environment(
    monkeypatch,
):
    monkeypatch.setenv(
        "CONVERSATION_DATABASE_PATH",
        "custom/conversation.sqlite",
    )

    assert (
        get_settings().conversation_database_path
        == "custom/conversation.sqlite"
    )
