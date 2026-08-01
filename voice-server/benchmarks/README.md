# ASR Benchmark Runner

This development-only runner measures a fresh FunASR runtime without starting
the Voice Server or changing its production diagnostics.

From `voice-server/`, configure the provider and device, then run:

```powershell
$env:COMPANION_ASR_PROVIDER = "funasr"
$env:COMPANION_ASR_DEVICE = "cpu" # or cuda:0
uv run --extra funasr python benchmarks/benchmark_asr.py
```

The runner generates deterministic silent mono PCM WAV data in memory for 5,
10, and 30 second tests. Inference time is end-to-end adapter latency, including
temporary-file handling and result parsing. Reports are written atomically with
a unique filename under `benchmarks/results/`, whose generated JSON files are
ignored by Git.

For an offline acceptance check, disable model downloads:

```powershell
$env:COMPANION_ASR_ALLOW_DOWNLOAD = "false"
uv run --extra funasr python benchmarks/benchmark_asr.py
```

The command exits with a non-zero status and a concise error if the model,
FunASR dependency, requested CUDA device, audio generation, or inference is
unavailable. It never falls back to the mock provider.
