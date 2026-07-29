from app.core.planning import SimplePlanner
from app.core.runtime.builder import build_runtime
from app.modules.planning.bridge import PlanTaskBridge


def test_builder_injects_independent_simple_planners(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(tmp_path / "task.db"),
    )

    first_runtime = build_runtime()
    second_runtime = build_runtime()

    first_planner = first_runtime.orchestrator.planner
    second_planner = second_runtime.orchestrator.planner
    assert isinstance(first_planner, SimplePlanner)
    assert isinstance(second_planner, SimplePlanner)
    assert first_planner is not second_planner

    decision = first_runtime.orchestrator.plan(
        "Plan a trip"
    )
    assert decision.goal == "Plan a trip"
    assert decision.steps == []


def test_builder_shares_task_service_with_plan_bridge(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setenv(
        "TASK_DATABASE_PATH",
        str(tmp_path / "task.db"),
    )

    runtime = build_runtime()
    orchestrator = runtime.orchestrator
    bridge = orchestrator.plan_task_bridge
    registry = (
        runtime
        .agent_controller
        .agent_loop
        .tool_provider
        .executor
        .registry
    )
    create_task_tool = registry.get("create_task")

    assert isinstance(bridge, PlanTaskBridge)
    assert bridge.task_service is orchestrator.task_service
    assert (
        create_task_tool.task_service
        is orchestrator.task_service
    )
