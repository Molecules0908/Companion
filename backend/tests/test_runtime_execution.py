from app.core.execution import ExecutionEngine
from app.core.runtime.builder import build_runtime


def test_builder_injects_engine_with_shared_dependencies(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(tmp_path / "task.db"),
    )

    runtime = build_runtime()
    orchestrator = runtime.orchestrator
    engine = orchestrator.execution_engine
    agent_provider = (
        runtime
        .agent_controller
        .agent_loop
        .tool_provider
    )
    registry = agent_provider.executor.registry
    create_task_tool = registry.get("create_task")

    assert isinstance(engine, ExecutionEngine)
    assert engine.task_service is orchestrator.task_service
    assert (
        engine.task_service
        is orchestrator.plan_task_bridge.task_service
    )
    assert (
        engine.task_service
        is create_task_tool.task_service
    )
    assert engine.tool_provider is agent_provider
