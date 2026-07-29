import pytest


@pytest.fixture(autouse=True)
def isolated_database_paths(
    tmp_path,
    monkeypatch,
    request,
):
    """Keep Task and Memory SQLite files isolated per test."""

    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(tmp_path / "default-task.db"),
    )
    monkeypatch.setenv(
        "MEMORY_DATABASE_PATH",
        str(tmp_path / "default-memory.db"),
    )
    monkeypatch.setenv(
        "CONVERSATION_DATABASE_PATH",
        str(tmp_path / "default-conversation.db"),
    )
    monkeypatch.setenv(
        "COMPANION_DATABASE_PATH",
        str(tmp_path / "default-companion.db"),
    )
    monkeypatch.setenv(
        "VISION_DATABASE_PATH",
        str(tmp_path / "default-vision.db"),
    )
    if request.node.path.name != (
        "test_glm_provider_integration.py"
    ):
        monkeypatch.delenv(
            "GLM_API_KEY",
            raising=False,
        )
        monkeypatch.delenv(
            "GLM_MODEL",
            raising=False,
        )
