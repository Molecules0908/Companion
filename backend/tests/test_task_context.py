from app.core.agent.context import AgentContext
from app.core.agent.context_formatter import build_prompt_context
from app.core.task import Task, TaskStatus


def make_task() -> Task:
    return Task(
        user_id="user-1",
        title="Hangzhou trip",
        description="Plan a three-day trip.",
        status=TaskStatus.RUNNING,
    )


def test_agent_context_contains_tasks():
    task = make_task()
    context = AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Continue",
        memories=[],
        personality=None,
        emotion=None,
        tools=[],
        observations=[],
        tasks=[task],
    )

    assert context.tasks == [task]


def test_formatter_outputs_current_tasks():
    task = make_task()
    context = AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Continue",
        memories=[],
        personality=None,
        emotion=None,
        tools=[],
        observations=[],
        tasks=[task],
    )

    prompt = build_prompt_context(context)

    assert "Current Tasks:" in prompt
    assert f'"task_id": "{task.task_id}"' in prompt
    assert '"title": "Hangzhou trip"' in prompt
    assert '"status": "RUNNING"' in prompt


def test_formatter_marks_empty_task_list():
    context = AgentContext(
        user_id="user-1",
        conversation_id="conversation-1",
        message="Hello",
        memories=[],
        personality=None,
        emotion=None,
        tools=[],
        observations=[],
        tasks=[],
    )

    prompt = build_prompt_context(context)

    assert "Current Tasks:\n[]" in prompt
    assert "No active tasks." in prompt
