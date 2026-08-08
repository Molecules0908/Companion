# Companion Voice Server

Independent local ASR/TTS service boundary for Companion Desktop. v0.62 uses deterministic mock services and does not load speech models.

## Run

```powershell
uv sync --group dev
uv run uvicorn main:app --host 127.0.0.1 --port 8001
```

Desktop connects to `http://127.0.0.1:8001` by default. Set `COMPANION_VOICE_SERVER_URL` before starting Electron to override it.

## Verify

```powershell
uv run pytest
```
## ASR providers

The default ASR provider remains deterministic and does not load a speech model:

```powershell
uv run uvicorn app.main:app --host 127.0.0.1 --port 8001
```

To enable FunASR, install the optional dependency group and select the provider:

```powershell
uv sync --extra funasr
$env:COMPANION_ASR_PROVIDER = "funasr"
$env:COMPANION_ASR_DEVICE = "auto"
$env:COMPANION_ASR_ALLOW_DOWNLOAD = "true"
uv run uvicorn app.main:app --host 127.0.0.1 --port 8001
```

`COMPANION_ASR_DEVICE` accepts `auto`, `cpu`, or `cuda:0`. `auto` uses CUDA
when PyTorch reports it available and otherwise uses CPU. Explicit `cuda:0`
is strict and reports a model loading error when CUDA is unavailable.

`COMPANION_ASR_MAX_AUDIO_BYTES` controls the maximum upload size and defaults
to 25 MiB. Oversized uploads are rejected before model inference.

FunASR models are cached outside the repository in the operating-system user
data directory. Set `COMPANION_VOICE_DATA_DIR` to override that root. Set
`COMPANION_ASR_ALLOW_DOWNLOAD=false` to require an existing cache and prohibit
model downloads; a missing cache is then reported as `not_found`.

## CosyVoice2 zero-shot validation

The local validation entry uses `CosyVoice2-0.5B` with a zero-shot reference
speaker. It is intentionally separate from the production `/tts` provider
selection and does not modify CosyVoice source code.

The initial voice profile lives at `voices/default/config.json`. Additional
profile directories can be added later without changing the minimal provider.

Run the unit-level provider test without loading the real model:

```powershell
uv run pytest tests/test_cosyvoice.py -q
```

Run the real model validation with the Python environment in which CosyVoice
is importable:

```powershell
$env:PYTHONPATH = "D:/Projects/AI/CosyVoice"
python tests/test_cosyvoice.py
```

The real run loads `D:/Projects/AI/Models/CosyVoice2-0.5B`, uses
`D:/Projects/AI/CosyVoice/asset/zero_shot_prompt.wav`, and writes the generated
PCM WAV to `output/test.wav`.
