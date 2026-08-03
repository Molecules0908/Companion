from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FunASRModelConfig:
    asr_name: str
    asr_revision: str
    vad_name: str
    vad_revision: str
    punc_name: str
    punc_revision: str


FUNASR_MODEL_CONFIG = FunASRModelConfig(
    asr_name="paraformer-zh",
    asr_revision="v2.0.4",
    vad_name="fsmn-vad",
    vad_revision="v2.0.4",
    punc_name="ct-punc",
    punc_revision="v2.0.4",
)

ASR_MODEL_NAME = FUNASR_MODEL_CONFIG.asr_name
ASR_MODEL_REVISION = FUNASR_MODEL_CONFIG.asr_revision
VAD_MODEL_NAME = FUNASR_MODEL_CONFIG.vad_name
VAD_MODEL_REVISION = FUNASR_MODEL_CONFIG.vad_revision
PUNC_MODEL_NAME = FUNASR_MODEL_CONFIG.punc_name
PUNC_MODEL_REVISION = FUNASR_MODEL_CONFIG.punc_revision
