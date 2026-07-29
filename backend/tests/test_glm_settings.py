from app.core.config.settings import Settings, get_settings


def test_glm_settings_defaults():
    settings = Settings()

    assert settings.glm_api_key == ""
    assert settings.glm_model == "glm-4-flash"


def test_glm_settings_read_environment(monkeypatch):
    monkeypatch.setenv("GLM_API_KEY", "glm-test-key")
    monkeypatch.setenv("GLM_MODEL", "glm-test-model")

    settings = get_settings()

    assert settings.glm_api_key == "glm-test-key"
    assert settings.glm_model == "glm-test-model"
