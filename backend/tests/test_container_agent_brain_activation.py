from app.core.config.settings import Settings
from app.core.container import get_chat_service, get_runtime
from app.modules.agent import AgentBrain


def clear_container_caches():
    get_chat_service.cache_clear()
    get_runtime.cache_clear()


def test_container_passes_settings_snapshot_to_builder(
    monkeypatch,
):
    captured: list[Settings] = []
    sentinel = object()

    def recording_builder(
        *,
        settings: Settings,
    ):
        captured.append(settings)
        return sentinel

    monkeypatch.setattr(
        "app.core.container.build_runtime",
        recording_builder,
    )
    clear_container_caches()
    try:
        assert get_runtime() is sentinel
    finally:
        clear_container_caches()

    assert len(captured) == 1
    assert isinstance(captured[0], Settings)


def test_container_caches_glm_runtime_and_reuses_controller(
    monkeypatch,
):
    monkeypatch.setenv("GLM_API_KEY", "container-test-key")
    monkeypatch.setenv("GLM_MODEL", "container-test-model")
    clear_container_caches()
    try:
        runtime = get_runtime()
        same_runtime = get_runtime()
        chat_service = get_chat_service()

        assert same_runtime is runtime
        assert isinstance(
            runtime.orchestrator.agent_brain,
            AgentBrain,
        )
        provider = (
            runtime.orchestrator.agent_brain
            .llm_service.provider
        )
        assert provider.api_key == "container-test-key"
        assert provider.model == "container-test-model"
        assert (
            chat_service.agent_controller
            is runtime.agent_controller
        )
    finally:
        clear_container_caches()
