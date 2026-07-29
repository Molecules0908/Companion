from app.core.runtime.builder import build_runtime
from app.modules.avatar import RuleBasedAvatarController


def test_builder_injects_rule_based_avatar_controller():
    runtime = build_runtime()

    assert isinstance(
        runtime.orchestrator.avatar_controller,
        RuleBasedAvatarController,
    )
