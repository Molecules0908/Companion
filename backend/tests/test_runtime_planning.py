from app.core.planning import SimplePlanner
from app.core.runtime.builder import build_runtime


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
