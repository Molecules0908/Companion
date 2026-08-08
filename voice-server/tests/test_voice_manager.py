from importlib.util import find_spec
import json
from pathlib import Path

import pytest


def _voice_manager_class():
    if find_spec("managers") is None:
        pytest.fail("VoiceManager package is missing")
    from managers.voice_manager import VoiceManager

    return VoiceManager


def _write_voice(
    voices_dir: Path,
    voice_id: str,
    *,
    prompt_text: str,
    include_prompt: bool = True,
) -> None:
    voice_dir = voices_dir / voice_id
    voice_dir.mkdir(parents=True)
    (voice_dir / "config.json").write_text(
        json.dumps(
            {
                "id": voice_id,
                "name": voice_id.title(),
                "description": f"{voice_id} voice",
                "prompt_audio": "prompt.wav",
                "prompt_text": prompt_text,
            }
        ),
        encoding="utf-8",
    )
    if include_prompt:
        (voice_dir / "prompt.wav").write_bytes(b"RIFFtest-WAVE")


def test_default_voice_loads_from_its_directory(tmp_path):
    _write_voice(tmp_path, "default", prompt_text="default prompt")

    voice = _voice_manager_class()(tmp_path).get_voice("default")

    assert voice == {
        "id": "default",
        "name": "Default",
        "description": "default voice",
        "prompt_audio": str((tmp_path / "default" / "prompt.wav").resolve()),
        "prompt_text": "default prompt",
    }


def test_different_voice_ids_return_different_prompts(tmp_path):
    _write_voice(tmp_path, "default", prompt_text="default prompt")
    _write_voice(tmp_path, "robot", prompt_text="robot prompt")
    manager = _voice_manager_class()(tmp_path)

    assert manager.get_voice("default")["prompt_text"] == "default prompt"
    assert manager.get_voice("robot")["prompt_text"] == "robot prompt"


def test_list_voices_returns_default_and_test_voice(tmp_path):
    _write_voice(tmp_path, "default", prompt_text="default prompt")
    _write_voice(tmp_path, "test_voice", prompt_text="test prompt")

    voices = _voice_manager_class()(tmp_path).list_voices()

    assert voices == [
        {
            "id": "default",
            "name": "Default",
            "description": "default voice",
        },
        {
            "id": "test_voice",
            "name": "Test_Voice",
            "description": "test_voice voice",
        },
    ]


def test_list_voices_ignores_hidden_entries_and_files(tmp_path):
    _write_voice(tmp_path, "default", prompt_text="default prompt")
    _write_voice(tmp_path, ".hidden", prompt_text="hidden prompt")
    (tmp_path / "notes.txt").write_text("not a voice", encoding="utf-8")

    assert [
        voice["id"] for voice in _voice_manager_class()(tmp_path).list_voices()
    ] == ["default"]


def test_list_voices_reports_invalid_visible_config(tmp_path):
    _write_voice(tmp_path, "default", prompt_text="default prompt")
    broken_dir = tmp_path / "broken"
    broken_dir.mkdir()
    (broken_dir / "config.json").write_text("{}", encoding="utf-8")

    with pytest.raises(ValueError, match="id"):
        _voice_manager_class()(tmp_path).list_voices()


@pytest.mark.parametrize("voice_id", ["missing", "../default", "", "a/b"])
def test_invalid_or_missing_voice_id_raises_clear_error(tmp_path, voice_id):
    with pytest.raises((ValueError, FileNotFoundError), match="voice"):
        _voice_manager_class()(tmp_path).get_voice(voice_id)


def test_missing_prompt_wav_raises_clear_error(tmp_path):
    _write_voice(
        tmp_path, "default", prompt_text="default prompt", include_prompt=False
    )

    with pytest.raises(FileNotFoundError, match="prompt"):
        _voice_manager_class()(tmp_path).get_voice("default")


def test_get_preview_path_returns_none_until_preview_exists(tmp_path):
    _write_voice(tmp_path, "default", prompt_text="default prompt")
    manager = _voice_manager_class()(tmp_path)

    assert manager.get_preview_path("default") is None

    preview_path = (tmp_path / "default" / "preview.wav").resolve()
    preview_path.write_bytes(b"RIFFpreview-WAVE")
    assert manager.get_preview_path("default") == str(preview_path)


def test_config_cannot_escape_voice_directory(tmp_path):
    _write_voice(tmp_path, "default", prompt_text="default prompt")
    config_path = tmp_path / "default" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["prompt_audio"] = "../outside.wav"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    (tmp_path / "outside.wav").write_bytes(b"RIFFtest-WAVE")

    with pytest.raises(ValueError, match="voice directory"):
        _voice_manager_class()(tmp_path).get_voice("default")


def test_missing_config_field_raises_clear_error(tmp_path):
    _write_voice(tmp_path, "default", prompt_text="default prompt")
    config_path = tmp_path / "default" / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    del config["description"]
    config_path.write_text(json.dumps(config), encoding="utf-8")

    with pytest.raises(ValueError, match="description"):
        _voice_manager_class()(tmp_path).get_voice("default")
