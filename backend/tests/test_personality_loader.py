from app.modules.personality.loader import PersonalityLoader


def test_load_personality():

    loader = PersonalityLoader(
        "app/core/config/personality.json"
    )

    profile = loader.load()

    assert profile.name == "Companion"

    assert profile.style == "warm"

    assert "patient" in profile.traits