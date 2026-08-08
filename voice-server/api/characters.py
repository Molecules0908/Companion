"""Read-only Character System API."""

from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

from managers.character_manager import (
    CharacterConfigurationError,
    CharacterManager,
)
from managers.voice_manager import VoiceManager
from providers.cosyvoice_provider import DEFAULT_VOICES_DIR
from services.persona_builder import PersonaBuilder


router = APIRouter()
CHARACTERS_DIR = (Path(__file__).resolve().parents[1] / "characters").resolve()
character_manager = CharacterManager(
    CHARACTERS_DIR,
    VoiceManager(DEFAULT_VOICES_DIR),
)
persona_builder = PersonaBuilder()


@router.get("/characters")
async def list_characters() -> list[dict[str, str]]:
    try:
        return character_manager.list_characters()
    except CharacterConfigurationError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error


@router.get("/characters/{character_id}")
async def get_character(character_id: str) -> dict[str, Any]:
    try:
        return character_manager.get_character(character_id)
    except CharacterConfigurationError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(status_code=404, detail="Character not found") from error


@router.get("/characters/{character_id}/prompt")
async def get_character_prompt(character_id: str) -> dict[str, str]:
    try:
        character = character_manager.get_character(character_id)
        return {
            "character_id": character_id,
            "system_prompt": persona_builder.build(character),
        }
    except CharacterConfigurationError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(status_code=404, detail="Character not found") from error
