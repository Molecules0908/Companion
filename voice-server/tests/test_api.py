from fastapi.testclient import TestClient
import asyncio
import json
from pathlib import Path
import threading
from time import monotonic
import logging

from app.main import app
from services.asr.base import ASRInferenceError, ASRModelLoadError
from services.tts.models import AudioResult
from services.tts.errors import TTSModelLoadError, TTSSpeakerError
import pytest


client = TestClient(app)


def test_health_reports_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "voice-server",
        "version": "0.64",
    }


def test_asr_accepts_audio_multipart() -> None:
    response = client.post(
        "/asr",
        files={"audio": ("recording.webm", b"voice-bytes", "audio/webm")},
    )

    assert response.status_code == 200
    assert response.json() == {"text": "mock voice input"}


def test_asr_rejects_empty_audio() -> None:
    response = client.post(
        "/asr",
        files={"audio": ("empty.webm", b"", "audio/webm")},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "Audio payload is empty"}


def test_asr_rejects_non_audio_upload() -> None:
    response = client.post(
        "/asr",
        files={"audio": ("notes.txt", b"plain text", "text/plain")},
    )

    assert response.status_code == 422
    assert response.json() == {"detail": "Unsupported audio content type: text/plain"}


def test_asr_rejects_audio_larger_than_configured_limit(monkeypatch) -> None:
    from api import asr

    monkeypatch.setattr(asr, "MAX_AUDIO_BYTES", 4)
    response = client.post(
        "/asr",
        files={"audio": ("large.webm", b"12345", "audio/webm")},
    )

    assert response.status_code == 413
    assert response.json() == {"detail": "Audio payload exceeds 4 bytes"}


def test_asr_reports_model_unavailable(monkeypatch) -> None:
    from api import asr

    async def fail(_audio: bytes):
        raise ASRModelLoadError("FunASR model loading failed")

    monkeypatch.setattr(asr.asr_runtime, "transcribe", fail)
    response = client.post(
        "/asr",
        files={"audio": ("recording.webm", b"audio", "audio/webm")},
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "FunASR model loading failed"}


def test_asr_reports_inference_failure(monkeypatch) -> None:
    from api import asr

    async def fail(_audio: bytes):
        raise ASRInferenceError("FunASR inference failed")

    monkeypatch.setattr(asr.asr_runtime, "transcribe", fail)
    response = client.post(
        "/asr",
        files={"audio": ("recording.webm", b"audio", "audio/webm")},
    )

    assert response.status_code == 500
    assert response.json() == {"detail": "FunASR inference failed"}


def test_tts_returns_wav_audio() -> None:
    response = client.post("/tts", json={"text": "hello Companion"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/wav")
    assert response.content.startswith(b"RIFF")


def test_get_voices_returns_voice_summaries(monkeypatch) -> None:
    from api import tts

    monkeypatch.setattr(
        tts.voice_manager,
        "list_voices",
        lambda: [
            {
                "id": "default",
                "name": "Default",
                "description": "default voice",
            }
        ],
    )

    response = client.get("/voices")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": "default",
            "name": "Default",
            "description": "default voice",
        }
    ]


def test_tts_voice_id_mode_returns_audio_path(monkeypatch, tmp_path) -> None:
    from api import tts

    output_path = str((tmp_path / "default" / "generated.wav").resolve())

    class Provider:
        def generate(self, text, *, voice_id):
            assert text == "hello"
            assert voice_id == "default"
            return output_path

    monkeypatch.setattr(tts, "get_zero_shot_provider", lambda: Provider())

    response = client.post(
        "/tts", json={"text": "hello", "voice_id": "default"}
    )

    assert response.status_code == 200
    assert response.json() == {"audio_path": output_path}


def _write_preview_voice(voices_dir: Path, voice_id: str = "default") -> None:
    voice_dir = voices_dir / voice_id
    voice_dir.mkdir(parents=True)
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
    (voice_dir / "prompt.wav").write_bytes(b"RIFFprompt-WAVE")


def test_voice_preview_returns_404_for_missing_voice(monkeypatch, tmp_path):
    from api import tts
    from managers.voice_manager import VoiceManager

    monkeypatch.setattr(tts, "voice_manager", VoiceManager(tmp_path))

    response = client.get("/voices/not_exist/preview")

    assert response.status_code == 404


def test_voice_preview_generates_once_then_uses_cached_wav(
    monkeypatch, tmp_path
):
    from api import tts
    from managers.voice_manager import VoiceManager

    voices_dir = tmp_path / "voices"
    output_dir = tmp_path / "output" / "default"
    _write_preview_voice(voices_dir)
    calls = []

    class Provider:
        def generate(self, text, *, voice_id):
            calls.append((text, voice_id))
            output_dir.mkdir(parents=True, exist_ok=True)
            source = output_dir / "generated.wav"
            source.write_bytes(b"RIFFgenerated-WAVE")
            return str(source.resolve())

    monkeypatch.setattr(tts, "voice_manager", VoiceManager(voices_dir))
    monkeypatch.setattr(tts, "get_zero_shot_provider", lambda: Provider())
    monkeypatch.setattr(tts, "_preview_locks", {})

    first = client.get("/voices/default/preview")
    second = client.get("/voices/default/preview")

    assert first.status_code == 200
    assert first.headers["content-type"].startswith("audio/wav")
    assert first.content == b"RIFFgenerated-WAVE"
    assert second.status_code == 200
    assert len(calls) == 1
    assert calls == [(tts.PREVIEW_TEXT, "default")]
    assert (voices_dir / "default" / "preview.wav").is_file()


@pytest.mark.anyio
async def test_concurrent_voice_preview_requests_generate_once(
    monkeypatch, tmp_path
):
    from api import tts
    from managers.voice_manager import VoiceManager

    voices_dir = tmp_path / "voices"
    output_dir = tmp_path / "output" / "default"
    _write_preview_voice(voices_dir)
    calls = []

    class Provider:
        def generate(self, text, *, voice_id):
            calls.append((text, voice_id))
            output_dir.mkdir(parents=True, exist_ok=True)
            source = output_dir / "generated.wav"
            source.write_bytes(b"RIFFgenerated-WAVE")
            return str(source.resolve())

    monkeypatch.setattr(tts, "voice_manager", VoiceManager(voices_dir))
    monkeypatch.setattr(tts, "get_zero_shot_provider", lambda: Provider())
    monkeypatch.setattr(tts, "_preview_locks", {})

    responses = await asyncio.gather(
        *(tts.get_voice_preview("default") for _ in range(4))
    )

    assert len(responses) == 4
    assert len(calls) == 1


def test_tts_accepts_empty_optional_voice_objects_as_defaults() -> None:
    response = client.post(
        "/tts",
        json={"text": "hello", "voice_profile": {}, "voice_style": {}},
    )

    assert response.status_code == 200
    assert response.content.startswith(b"RIFF")


def test_tts_passes_optional_voice_profile_and_style_to_provider() -> None:
    calls = []

    class Provider:
        async def synthesize(self, text, voice_profile=None, voice_style=None):
            calls.append((text, voice_profile, voice_style))
            return AudioResult(
                audio=b"RIFF",
                media_type="audio/wav",
                sample_rate=16000,
                provider="test",
            )

    from api.tts import get_tts_provider
    app.dependency_overrides[get_tts_provider] = lambda: Provider()
    try:
        response = client.post(
            "/tts",
            json={
                "text": "hello",
                "voice_profile": {
                    "voice_id": "v1",
                    "name": "Companion",
                    "provider_type": "mock",
                    "language": "zh-CN",
                },
                "voice_style": {
                    "speaking_rate": 0.7,
                    "pitch": 0.5,
                    "emotion_strength": 0.8,
                    "tone": "bright",
                },
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert calls[0][1]["voice_id"] == "v1"
    assert calls[0][2]["tone"] == "bright"


def test_tts_rejects_empty_text() -> None:
    response = client.post("/tts", json={"text": ""})

    assert response.status_code == 422


def test_tts_reports_missing_sft_speaker_clearly() -> None:
    class Provider:
        async def synthesize(self, *_args, **_kwargs):
            raise TTSSpeakerError("speaker unavailable")

    from api.tts import get_tts_provider
    app.dependency_overrides[get_tts_provider] = lambda: Provider()
    try:
        response = client.post("/tts", json={"text": "hello"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 422
    assert response.json() == {"detail": "speaker unavailable"}


def test_tts_reports_real_model_load_failure_without_mock_audio() -> None:
    from api.tts import get_tts_provider

    def fail():
        raise TTSModelLoadError("CosyVoice model failed")

    app.dependency_overrides[get_tts_provider] = fail
    try:
        response = client.post("/tts", json={"text": "hello"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"detail": "CosyVoice model failed"}
    assert not response.content.startswith(b"RIFF")


def test_voice_server_lifespan_initializes_tts_runtime_once(monkeypatch):
    from app import main

    calls = []
    original = main.tts_runtime.initialize
    monkeypatch.setattr(
        main.tts_runtime,
        "initialize",
        lambda: calls.append("initialize") or original(),
    )
    with TestClient(app):
        pass
    assert calls == ["initialize"]


def test_diagnostics_reports_service_runtime() -> None:
    response = client.get("/diagnostics")

    assert response.status_code == 200
    diagnostics = response.json()
    assert diagnostics["status"] == "ok"
    assert diagnostics["service"] == "voice-server"
    assert diagnostics["version"] == "0.64"
    assert isinstance(diagnostics["uptime"], int)
    assert diagnostics["uptime"] >= 0
    assert diagnostics["asrProvider"] == "mock"
    assert diagnostics["asrDevice"] == "cpu"
    assert diagnostics["modelStatus"] == "ready"
    assert diagnostics["modelName"] == "mock"
    assert diagnostics["modelPath"] == ""
    assert diagnostics["downloadEnabled"] is False
    assert diagnostics["downloadStatus"] == "disabled"
    assert diagnostics["modelLoadTime"] == 0.0
    assert diagnostics["warmupTime"] == 0.0
    assert diagnostics["lastInferenceTime"] == 0.0


def test_logs_lifecycle_and_voice_requests(caplog) -> None:
    caplog.set_level(logging.INFO, logger="companion.voice_server")

    with TestClient(app) as lifecycle_client:
        lifecycle_client.get("/health")
        lifecycle_client.post(
            "/asr",
            files={"audio": ("recording.webm", b"voice", "audio/webm")},
        )
        lifecycle_client.post("/tts", json={"text": "hello"})

    messages = [record.getMessage() for record in caplog.records]
    assert "voice_server_started" in messages
    assert "voice_health_checked" in messages
    assert "voice_asr_requested" in messages
    assert "voice_tts_requested" in messages
    assert "voice_server_stopped" in messages


def test_health_is_available_while_asr_initializes(monkeypatch) -> None:
    from app import main

    release = threading.Event()
    release_timer = threading.Timer(0.5, release.set)

    def slow_initialize() -> bool:
        release.wait(timeout=1)
        return True

    monkeypatch.setattr(main.asr_runtime, "initialize", slow_initialize)
    started = monotonic()
    release_timer.start()
    with TestClient(app) as lifecycle_client:
        startup_elapsed = monotonic() - started
        response = lifecycle_client.get("/health")
        release.set()

    assert response.status_code == 200
    assert startup_elapsed < 0.2


def test_logs_unhandled_service_errors(caplog, monkeypatch) -> None:
    from api import asr

    async def fail(_audio: bytes) -> str:
        raise RuntimeError("secret audio payload")

    monkeypatch.setattr(asr.asr_runtime, "transcribe", fail)
    caplog.set_level(logging.ERROR, logger="companion.voice_server")
    error_client = TestClient(app, raise_server_exceptions=False)

    response = error_client.post(
        "/asr",
        files={"audio": ("recording.webm", b"voice", "audio/webm")},
    )

    assert response.status_code == 500
    assert any(
        record.getMessage() == "voice_request_failed error_type=RuntimeError"
        for record in caplog.records
    )
    assert all("secret audio payload" not in record.getMessage() for record in caplog.records)
    assert all(record.exc_info is None for record in caplog.records)
