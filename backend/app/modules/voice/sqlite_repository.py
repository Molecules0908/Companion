import json
from pathlib import Path
import sqlite3

from app.core.voice import VoiceProfile


class SQLiteVoiceRepository:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS voice_profiles (
                    voice_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    provider_type TEXT NOT NULL,
                    language TEXT NOT NULL,
                    speaker_id TEXT,
                    style_config TEXT NOT NULL
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def get_profile(self, voice_id: str) -> VoiceProfile | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM voice_profiles WHERE voice_id = ?", (voice_id,)
            ).fetchone()
        if row is None:
            return None
        return VoiceProfile(
            voice_id=row["voice_id"],
            name=row["name"],
            provider_type=row["provider_type"],
            language=row["language"],
            speaker_id=row["speaker_id"],
            style_config=json.loads(row["style_config"]),
        )

    def save_profile(self, profile: VoiceProfile) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO voice_profiles (
                    voice_id, name, provider_type, language, speaker_id, style_config
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(voice_id) DO UPDATE SET
                    name=excluded.name,
                    provider_type=excluded.provider_type,
                    language=excluded.language,
                    speaker_id=excluded.speaker_id,
                    style_config=excluded.style_config
                """,
                (
                    profile.voice_id,
                    profile.name,
                    profile.provider_type,
                    profile.language,
                    profile.speaker_id,
                    json.dumps(
                        profile.to_dict()["style_config"],
                        ensure_ascii=False,
                    ),
                ),
            )
