"""Directory-backed voice profile loader."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


REQUIRED_FIELDS = (
    "id",
    "name",
    "description",
    "prompt_audio",
    "prompt_text",
)


class VoiceManager:
    def __init__(self, voices_dir: str | Path) -> None:
        self.voices_dir = Path(voices_dir).expanduser().resolve()

    def get_voice(self, voice_id: str) -> dict[str, str]:
        if (
            not isinstance(voice_id, str)
            or not voice_id
            or Path(voice_id).name != voice_id
            or "/" in voice_id
            or "\\" in voice_id
        ):
            raise ValueError(f"Invalid voice id: {voice_id!r}")

        voice_dir = (self.voices_dir / voice_id).resolve()
        if voice_dir.parent != self.voices_dir or not voice_dir.is_dir():
            raise FileNotFoundError(f"voice does not exist: {voice_id}")
        config_path = voice_dir / "config.json"
        if not config_path.is_file():
            raise FileNotFoundError(f"Voice config does not exist: {config_path}")

        try:
            config: dict[str, Any] = json.loads(
                config_path.read_text(encoding="utf-8")
            )
        except (json.JSONDecodeError, OSError) as error:
            raise ValueError(f"Voice config is invalid: {config_path}") from error

        for field in REQUIRED_FIELDS:
            value = config.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Voice config field is missing: {field}")
        if config["id"] != voice_id:
            raise ValueError("Voice config id does not match voice directory")

        prompt_path = (voice_dir / config["prompt_audio"]).resolve()
        if prompt_path.parent != voice_dir:
            raise ValueError("Voice prompt_audio must stay inside voice directory")
        if not prompt_path.is_file():
            raise FileNotFoundError(f"Voice prompt audio does not exist: {prompt_path}")

        return {
            "id": voice_id,
            "name": config["name"],
            "description": config["description"],
            "prompt_audio": str(prompt_path),
            "prompt_text": config["prompt_text"],
        }

    def list_voices(self) -> list[dict[str, str]]:
        if not self.voices_dir.is_dir():
            return []
        voices: list[dict[str, str]] = []
        for entry in sorted(self.voices_dir.iterdir(), key=lambda path: path.name):
            if entry.name.startswith(".") or not entry.is_dir():
                continue
            voice = self.get_voice(entry.name)
            voices.append(
                {
                    "id": voice["id"],
                    "name": voice["name"],
                    "description": voice["description"],
                }
            )
        return voices

    def get_preview_path(self, voice_id: str) -> str | None:
        voice = self.get_voice(voice_id)
        preview_path = (Path(voice["prompt_audio"]).parent / "preview.wav").resolve()
        return str(preview_path) if preview_path.is_file() else None
