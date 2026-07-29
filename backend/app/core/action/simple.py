from app.core.action.models import ActionDecision
from app.core.action.resolver import (
    ActionResolutionError,
    ActionResolver,
)
from app.core.task.step import TaskStep


ActionRule = tuple[str, dict[str, object]]


class SimpleActionResolver(ActionResolver):
    """Resolve actions through exact task-step title rules."""

    def __init__(
        self,
        rules: dict[str, ActionRule] | None = None,
    ) -> None:
        self._rules = {
            title: (tool_name, dict(arguments))
            for title, (tool_name, arguments) in (
                rules or {}
            ).items()
        }

    def resolve(self, step: TaskStep) -> ActionDecision:
        try:
            tool_name, arguments = self._rules[step.title]
        except KeyError:
            raise ActionResolutionError(
                f"No action rule for step: {step.title}"
            ) from None

        return ActionDecision(
            step_id=step.step_id,
            tool_name=tool_name,
            arguments=arguments,
        )
