from importlib.util import find_spec
import json
from pathlib import Path

import pytest

from managers.voice_manager import VoiceManager


def _character_manager_class():
    if find_spec("managers.character_manager") is None:
        pytest.fail("CharacterManager module is missing")
    from managers.character_manager import CharacterConfigurationError
    from managers.character_manager import CharacterManager

    return CharacterManager, CharacterConfigurationError


def _write_voice(voices_dir: Path, voice_id: str) -> None:
    voice_dir = voices_dir / voice_id
    voice_dir.mkdir(parents=True)
    (voice_dir / "prompt.wav").write_bytes(b"RIFFprompt-WAVE")
    (voice_dir / "config.json").write_text(
        json.dumps(
            {
                "id": voice_id,
                "name": voice_id,
                "description": f"{voice_id} voice",
                "prompt_audio": "prompt.wav",
                "prompt_text": "prompt",
            }
        ),
        encoding="utf-8",
    )


def _write_character(
    characters_dir: Path,
    character_id: str,
    voice_id: str,
    *,
    traits=None,
) -> None:
    character_dir = characters_dir / character_id
    character_dir.mkdir(parents=True)
    (character_dir / "config.json").write_text(
        json.dumps(
            {
                "id": character_id,
                "name": character_id.title(),
                "description": f"{character_id} character",
                "voice_id": voice_id,
                "persona": {"traits": traits or ["warm"]},
                "speaking_style": {
                    "tone": "friendly",
                    "sentence_length": "short",
                },
            }
        ),
        encoding="utf-8",
    )


def _manager(tmp_path):
    characters_dir = tmp_path / "characters"
    voices_dir = tmp_path / "voices"
    _write_voice(voices_dir, "default")
    _write_voice(voices_dir, "test_voice")
    CharacterManager, _ = _character_manager_class()
    return CharacterManager(characters_dir, VoiceManager(voices_dir)), characters_dir


def test_default_and_momo_characters_can_be_read(tmp_path):
    manager, characters_dir = _manager(tmp_path)
    _write_character(characters_dir, "default", "default")
    _write_character(characters_dir, "momo", "test_voice", traits=["活泼", "温暖"])

    assert manager.get_character("default")["voice_id"] == "default"
    assert manager.get_character("momo")["persona"]["traits"] == ["活泼", "温暖"]


def test_list_characters_returns_summaries(tmp_path):
    manager, characters_dir = _manager(tmp_path)
    _write_character(characters_dir, "default", "default")
    _write_character(characters_dir, "momo", "test_voice")

    assert manager.list_characters() == [
        {
            "id": "default",
            "name": "Default",
            "description": "default character",
            "voice_id": "default",
        },
        {
            "id": "momo",
            "name": "Momo",
            "description": "momo character",
            "voice_id": "test_voice",
        },
    ]


@pytest.mark.parametrize("character_id", ["../default", "a/b", "", ".hidden"])
def test_invalid_character_path_is_rejected(tmp_path, character_id):
    manager, _ = _manager(tmp_path)

    with pytest.raises(ValueError, match="character id"):
        manager.get_character(character_id)


def test_missing_character_raises_clear_error(tmp_path):
    manager, _ = _manager(tmp_path)

    with pytest.raises(FileNotFoundError, match="character does not exist"):
        manager.get_character("missing")


def test_missing_voice_id_raises_configuration_error(tmp_path):
    manager, characters_dir = _manager(tmp_path)
    _write_character(characters_dir, "broken", "missing_voice")
    _, ConfigurationError = _character_manager_class()

    with pytest.raises(ConfigurationError, match="voice_id.*missing_voice"):
        manager.get_character("broken")


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda config: config.pop("description"), "description"),
        (lambda config: config.update(persona={"traits": []}), "traits"),
        (
            lambda config: config.update(
                speaking_style={"sentence_length": "short"}
            ),
            "tone",
        ),
    ],
)
def test_invalid_json_fields_raise_configuration_error(
    tmp_path, mutation, message
):
    manager, characters_dir = _manager(tmp_path)
    _write_character(characters_dir, "broken", "default")
    config_path = characters_dir / "broken" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    mutation(config)
    config_path.write_text(json.dumps(config), encoding="utf-8")
    _, ConfigurationError = _character_manager_class()

    with pytest.raises(ConfigurationError, match=message):
        manager.get_character("broken")
