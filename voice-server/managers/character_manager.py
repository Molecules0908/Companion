"""Directory-backed Companion character configuration."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from managers.voice_manager import VoiceManager


class CharacterConfigurationError(ValueError):
    """Raised when a visible character configuration is invalid."""


class CharacterManager:
    def __init__(
        self,
        characters_dir: str | Path,
        voice_manager: VoiceManager,
    ) -> None:
        self.characters_dir = Path(characters_dir).expanduser().resolve()
        self.voice_manager = voice_manager

    def get_character(self, character_id: str) -> dict[str, Any]:
        if (
            not isinstance(character_id, str)
            or not character_id
            or character_id.startswith(".")
            or Path(character_id).name != character_id
            or "/" in character_id
            or "\\" in character_id
        ):
            raise ValueError(f"Invalid character id: {character_id!r}")

        character_dir = (self.characters_dir / character_id).resolve()
        if character_dir.parent != self.characters_dir or not character_dir.is_dir():
            raise FileNotFoundError(f"character does not exist: {character_id}")
        config_path = character_dir / "config.json"
        if not config_path.is_file():
            raise CharacterConfigurationError(
                f"Character config does not exist: {config_path}"
            )
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as error:
            raise CharacterConfigurationError(
                f"Character config is invalid: {config_path}"
            ) from error
        if not isinstance(config, dict):
            raise CharacterConfigurationError("Character config must be an object")

        for field in ("id", "name", "description", "voice_id"):
            _require_non_empty_string(config, field)
        if config["id"] != character_id:
            raise CharacterConfigurationError(
                "Character config id does not match character directory"
            )

        persona = config.get("persona")
        if not isinstance(persona, dict):
            raise CharacterConfigurationError("Character persona is required")
        traits = persona.get("traits")
        if (
            not isinstance(traits, list)
            or not traits
            or any(not isinstance(item, str) or not item.strip() for item in traits)
        ):
            raise CharacterConfigurationError(
                "Character persona traits must be a non-empty string list"
            )

        speaking_style = config.get("speaking_style")
        if not isinstance(speaking_style, dict):
            raise CharacterConfigurationError(
                "Character speaking_style is required"
            )
        _require_non_empty_string(speaking_style, "tone")
        _require_non_empty_string(speaking_style, "sentence_length")

        try:
            self.voice_manager.get_voice(config["voice_id"])
        except (FileNotFoundError, ValueError) as error:
            raise CharacterConfigurationError(
                f"Character voice_id does not exist: {config['voice_id']}"
            ) from error
        return config

    def list_characters(self) -> list[dict[str, str]]:
        if not self.characters_dir.is_dir():
            return []
        characters: list[dict[str, str]] = []
        for entry in sorted(
            self.characters_dir.iterdir(), key=lambda path: path.name
        ):
            if entry.name.startswith(".") or not entry.is_dir():
                continue
            character = self.get_character(entry.name)
            characters.append(
                {
                    "id": character["id"],
                    "name": character["name"],
                    "description": character["description"],
                    "voice_id": character["voice_id"],
                }
            )
        return characters


def _require_non_empty_string(container: dict[str, Any], field: str) -> None:
    value = container.get(field)
    if not isinstance(value, str) or not value.strip():
        raise CharacterConfigurationError(
            f"Character config field is missing: {field}"
        )
