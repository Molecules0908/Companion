import pytest

from app.core.task import Task, TaskStatus
from app.modules.task.service import TaskService


class FakeTaskStore:
    def __init__(self) -> None:
        self.tasks: dict[str, Task] = {}

    def save(self, task: Task) -> None:
        if task.task_id in self.tasks:
            raise KeyError(task.task_id)
        self.tasks[task.task_id] = task

    def get(self, task_id: str) -> Task | None:
        return self.tasks.get(task_id)

    def list_by_user(self, user_id: str) -> list[Task]:
        return [
            task
            for task in self.tasks.values()
            if task.user_id == user_id
        ]

    def update(self, task: Task) -> None:
        if task.task_id not in self.tasks:
            raise KeyError(task.task_id)
        self.tasks[task.task_id] = task

    def delete(self, task_id: str) -> None:
        self.tasks.pop(task_id, None)


def make_service() -> TaskService:
    return TaskService(FakeTaskStore())


def test_create_and_get_task():
    service = make_service()

    task = service.create_task(
        user_id="user-1",
        title="Plan a trip",
        description="Create a three-day itinerary.",
    )

    assert task.status is TaskStatus.PENDING
    assert service.get_task(task.task_id) is task


def test_list_tasks_is_isolated_by_user():
    service = make_service()
    first = service.create_task("user-1", "First", "One")
    service.create_task("user-2", "Second", "Two")

    assert service.list_tasks("user-1") == [first]


def test_update_status_replaces_immutable_task():
    service = make_service()
    original = service.create_task(
        "user-1",
        "Plan a trip",
        "Create an itinerary.",
    )

    updated = service.update_status(
        original.task_id,
        TaskStatus.RUNNING,
    )

    assert updated is not original
    assert updated.task_id == original.task_id
    assert updated.status is TaskStatus.RUNNING
    assert updated.updated_at >= original.updated_at
    assert service.get_task(original.task_id) is updated


def test_delete_task():
    service = make_service()
    task = service.create_task(
        "user-1",
        "Plan a trip",
        "Create an itinerary.",
    )

    service.delete_task(task.task_id)

    assert service.list_tasks("user-1") == []


def test_get_missing_task_raises_key_error():
    service = make_service()

    with pytest.raises(KeyError, match="missing"):
        service.get_task("missing")


def test_update_missing_task_raises_key_error():
    service = make_service()

    with pytest.raises(KeyError, match="missing"):
        service.update_status(
            "missing",
            TaskStatus.RUNNING,
        )


def test_store_update_preserves_user_isolation():
    service = make_service()
    first = service.create_task("user-1", "First", "One")
    second = service.create_task("user-2", "Second", "Two")

    service.update_status(first.task_id, TaskStatus.COMPLETED)

    assert [
        task.task_id for task in service.list_tasks("user-1")
    ] == [first.task_id]
    assert service.list_tasks("user-2") == [second]
