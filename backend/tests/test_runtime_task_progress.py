from app.core.runtime.builder import build_runtime
from app.modules.task.progress import TaskProgressService


def test_builder_injects_progress_service_with_shared_task_service(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(tmp_path / "task.db"),
    )

    runtime = build_runtime()
    orchestrator = runtime.orchestrator
    progress_service = orchestrator.task_progress_service

    assert isinstance(progress_service, TaskProgressService)
    assert (
        progress_service.task_service
        is orchestrator.task_service
    )
    assert (
        progress_service.task_service
        is orchestrator.task_execution_loop.task_service
    )
