from app.core.runtime.builder import build_runtime
from app.core.task import TaskStatus


def test_task_persists_across_runtime_rebuild(
    tmp_path,
    monkeypatch,
):
    database_path = tmp_path / "task.db"
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(database_path),
    )
    first_runtime = build_runtime()
    created = (
        first_runtime
        .orchestrator
        .task_service
        .create_task(
            user_id="user-1",
            title="Plan a trip",
            description="Create a three-day itinerary.",
        )
    )
    del first_runtime

    second_runtime = build_runtime()
    restored = (
        second_runtime
        .orchestrator
        .task_service
        .get_task(created.task_id)
    )

    assert restored == created
    assert restored.status is TaskStatus.PENDING
    assert database_path.exists()
