# Companion Project Architecture

> 本文档基于 2026-08-05 工作区中的实际源码、目录和配置生成。它描述的是当前实现，而不是愿景文档。标记为 **Planned / Future** 的项目尚未形成当前可运行链路。

## 1. Project Overview

Companion 是一个模块化 AI 陪伴项目。当前代码库已经包含三个可交互客户端/服务边界：

- `backend/`：FastAPI Companion 核心，提供聊天、Agent 编排、持久化记忆、人格、关系、情绪、Avatar 和 Voice Context。
- `voice-server/`：独立 FastAPI 本地语音服务，提供 ASR、TTS、声音档案、角色配置和 Persona Prompt 查询。
- `desktop/`：Electron + Vue 桌面客户端，连接 Backend 和 Voice Server，提供文本聊天、麦克风录音、语音识别、条件式语音播放、Avatar 展示和桌面窗口管理。
- `frontend/`：独立 Vue Web Demo，通过 HTTP 调用 Backend `/chat`。

当前仓库不是单体应用。Backend 与 Voice Server 是两个独立 Python 进程，Desktop Electron Main 分别访问它们：Backend 默认地址为 `http://localhost:8000`，Voice Server 默认地址为 `http://127.0.0.1:8001`。

Voice Server 中的 Character/Persona 系统目前是独立能力，没有连接到 Backend 的 Agent Runtime。Backend 自身已有另一套 Companion Personality、Memory、Relationship、Emotion 和 Agent 实现。

## 2. Repository Structure

以下树省略 `.venv/`、`node_modules/`、缓存和构建产物：

```text
Companion/
├── backend/
│   ├── app/
│   │   ├── api/                 # Backend HTTP routes
│   │   ├── core/                # Agent、Runtime、契约和领域模型
│   │   ├── memory/              # 长期记忆实体、策略、检索和 SQLite Repository
│   │   ├── modules/             # Conversation、Personality、Relationship、Emotion、Avatar、Voice 等实现
│   │   ├── plugins/             # LLM 与工具插件
│   │   └── infrastructure/      # HTTP 等基础设施
│   ├── data/                    # 本地 SQLite 数据库
│   ├── docs/
│   └── tests/
├── desktop/
│   ├── electron/                # Electron Main、Preload、IPC、HTTP clients、进程/窗口管理
│   ├── src/                     # Vue Renderer、Avatar 与 Voice services
│   ├── assets/
│   ├── docs/
│   └── tests/
├── frontend/
│   ├── src/                     # Vue Web Demo
│   └── tests/
├── voice-server/
│   ├── api/                     # ASR、TTS、Voice、Character HTTP routes
│   ├── app/                     # FastAPI app 与 observability
│   ├── services/                # ASR/TTS runtime、Provider、model management、PersonaBuilder
│   ├── managers/                # VoiceManager、CharacterManager
│   ├── providers/               # CosyVoice2 zero-shot Provider
│   ├── voices/                  # 目录驱动的 Voice Profiles
│   ├── characters/              # 目录驱动的 Characters
│   ├── benchmarks/              # FunASR 独立 benchmark runner
│   ├── output/                  # 生成的本地音频（运行产物）
│   ├── docs/
│   └── tests/
├── hardware/                    # 当前只有占位文件；Hardware 为 Future
├── docs/                        # 跨模块架构与设计文档
├── docker/                      # 容器相关目录
├── scripts/                     # 项目脚本目录
└── research/                    # 研究资料目录
```

模块职责：

| 模块 | 当前职责 | 当前状态 |
| --- | --- | --- |
| Backend | Companion Chat/Agent、上下文编排和 SQLite 持久化 | 已实现 |
| Desktop | Electron 桌宠、聊天、录音、Voice Server 管理和播放 | 已实现 |
| Frontend | Browser Web Demo 与 Backend Chat 客户端 | 已实现 |
| Voice Server | 本地 ASR/TTS、Voice Profile、Character、Persona Prompt | 已实现 |
| Hardware | 未来硬件适配边界 | **Planned / Future** |
| Docs | 跨模块设计与阶段文档 | 已存在 |

## 3. Current Architecture

### 3.1 整体运行关系

```text
Web Browser (frontend/)
        │ HTTP /api/chat (Vite proxy)
        ▼
Companion Backend :8000

Electron Renderer (desktop/src/)
        │ restricted Preload API
        ▼
Electron Main (desktop/electron/)
        ├── HTTP /chat ───────────────► Companion Backend :8000
        └── HTTP /asr, /tts, /health ─► Voice Server :8001
                                              │
                                              ├── FunASR or Mock ASR
                                              ├── Mock or CosyVoice SFT TTS
                                              └── CosyVoice2 zero-shot Voice Profiles
```

Desktop Renderer 不直接访问 Backend 或 Voice Server HTTP。Preload 只暴露白名单方法；Electron Main 持有 HTTP client，并验证语音 IPC sender 和参数。

### 3.2 Backend Chat 链路

```text
POST /chat
  ↓
ChatService
  ↓
Conversation persistence + request execution contexts
  ↓
AgentController
  ↓
ConversationOrchestrator
  ├── Conversation history
  ├── Memory retrieval/intelligence
  ├── Personality context
  ├── Relationship context
  ├── Companion Emotion candidate
  ├── Avatar candidate
  ├── VoiceStyle/VoiceContext
  ├── Planner / tools / task execution
  └── LLMProvider
  ↓
Assistant message persistence
  ↓
Relationship / Emotion / Avatar candidate commits (fail-open)
  ↓
ChatResponse
```

Backend 默认 `LLM_PROVIDER=mock`。`LLMFactory` 也支持 DeepSeek；另有 GLM Provider/AgentBrain 路径，在配置 `GLM_API_KEY` 时启用。真实外部 LLM 都依赖相应配置，不是默认行为。

### 3.3 Voice Server 分层

```text
FastAPI Route
  ↓
Runtime / Manager
  ↓
Provider / Service
  ↓
Local model or deterministic mock
```

- ASR：`/asr` → `ASRRuntime` → `MockASRService` 或 `FunASRService` → ASR model management。
- 标准 TTS：`/tts` → `TTSRuntime` → `MockTTSProvider` 或 `CosyVoiceTTSProvider` → SFT engine。
- Voice Profile zero-shot：`/tts`（带 `voice_id`）→ `CosyVoiceProvider` → `VoiceManager` → CosyVoice2 `inference_zero_shot()`。
- Character：Character routes → `CharacterManager` → `characters/{id}/config.json`。
- Persona：Prompt route → `CharacterManager` → `PersonaBuilder`。

## 4. Voice System

### 4.1 ASR

ASR Provider 由以下环境变量选择：

- `COMPANION_ASR_PROVIDER=mock|funasr`，默认 `mock`。
- `COMPANION_ASR_DEVICE=auto|cpu|cuda:0`，默认 `auto`。
- `COMPANION_ASR_ALLOW_DOWNLOAD=true|false`，默认允许下载。
- `COMPANION_ASR_MAX_AUDIO_BYTES`，默认 25 MiB。

Desktop 启动其受管 Voice Server 时显式设置 `funasr`、`auto` 和允许下载。Voice Server 自己直接启动且未设置环境变量时仍默认使用 Mock ASR。

FunASR Runtime 负责设备解析、模型管理、初始化复用和诊断。独立 benchmark 位于 `voice-server/benchmarks/`，不在服务启动时自动运行。

### 4.2 两条 CosyVoice2 路径

当前代码中存在两条用途不同的 CosyVoice 集成：

1. **标准 TTS Provider 路径**
   - 由 `TTS_PROVIDER=mock|cosyvoice` 选择，默认 `mock`。
   - `cosyvoice` 需要 `TTS_MODEL_PATH`、`TTS_SPEAKER_ID` 和 `TTS_DEVICE`。
   - `CosyVoiceSFTEngine` 仅调用 `inference_sft()`，并验证 speaker 是否位于 `list_available_spks()`。
   - 返回内存中的 PCM WAV bytes，供普通 `/tts` 响应使用。

2. **目录驱动的 zero-shot Voice Profile 路径**
   - `CosyVoiceProvider` 加载一个 CosyVoice2 AutoModel。
   - 通过 `prompt_audio + prompt_text` 调用 `inference_zero_shot()`。
   - 参考 WAV 由 `soundfile` 读取，以避开新版 torchaudio/torchcodec 的加载路径。
   - 输出写入 `voice-server/output/{voice_id}/{uuid}.wav`，返回绝对路径。
   - 此路径用于带 `voice_id` 的 `/tts` 请求和 preview 懒生成。

这两条路径目前没有统一成同一个 Provider Runtime。

### 4.3 Voice Profiles 与 VoiceManager

每个声音位于：

```text
voices/{voice_id}/
├── config.json
├── prompt.wav
└── preview.wav        # 可选缓存
```

当前配置字段：

```json
{
  "id": "default",
  "name": "Default",
  "description": "默认陪伴声音",
  "prompt_audio": "prompt.wav",
  "prompt_text": "希望你以后能够做的比我还好呦。"
}
```

`VoiceManager`：

- 校验 `voice_id`，拒绝目录穿越。
- 要求配置 ID 与目录名一致。
- 要求 prompt 文件位于当前 Voice 目录内。
- 提供 `get_voice()`、`list_voices()` 和 `get_preview_path()`。

当前真实 Voice Profile 为 `default` 与 `test_voice`。

### 4.4 Preview 缓存

`GET /voices/{voice_id}/preview`：

- 若 `preview.wav` 已存在，直接返回。
- 若不存在，以固定试听文本调用 zero-shot Provider。
- 使用按 `voice_id` 管理的 `asyncio.Lock` 防止同一声音并发重复生成。
- 生成的 UUID WAV 被原子复制为 `voices/{voice_id}/preview.wav`。
- 普通 UUID 输出文件不会被删除。

## 5. Character System

Character 是 Voice Server 内的目录配置，不是 Backend `CompanionProfile` 的替代物。

目录：

```text
characters/{character_id}/
└── config.json
```

配置格式：

```json
{
  "id": "momo",
  "name": "Momo",
  "description": "可爱的AI陪伴伙伴",
  "voice_id": "test_voice",
  "persona": {
    "traits": ["活泼", "喜欢鼓励用户", "温暖"]
  },
  "speaking_style": {
    "tone": "friendly",
    "sentence_length": "short"
  }
}
```

`CharacterManager`：

- 校验 Character ID、JSON 类型、必填字段、traits 和 speaking style。
- 要求配置 ID 与目录一致。
- 通过 `VoiceManager.get_voice()` 验证 `voice_id` 确实存在。
- 不访问数据库，也不调用 TTS 或 LLM。

当前角色为 `default`（Companion/default voice）和 `momo`（Momo/test_voice）。

## 6. Persona System

`services/persona_builder.py` 中的 `PersonaBuilder` 把已校验的 Character dict 转换为确定性中文 System Prompt：

```text
你是 {name}，一个 AI 陪伴伙伴。

你的特点：
- {trait}

你的说话方式：

语气：
{tone}

回复长度：
{sentence_length}

你的目标：

陪伴用户，
提供自然、温暖、有帮助的交流。
```

输出固定使用 LF、无首尾空行。Builder 是纯转换逻辑，不访问文件、Manager、LLM、Memory 或 Agent。

当前用途仅为 `GET /characters/{character_id}/prompt`。Voice Server 尚未把该 Prompt 发送给 LLM；Backend Chat Runtime 也没有读取 Voice Server Character 配置。

## 7. Chat / LLM Status

### Backend

**已实现。** Backend 提供正式 `/chat` API、Conversation/Agent/Orchestrator、Memory、Personality、Relationship、Emotion、Avatar、Voice Context 和 LLM Provider 抽象。

当前 LLM 相关实现包括：

- 默认 Mock LLM。
- DeepSeek Provider，可由 `LLM_PROVIDER=deepseek` 选择。
- GLM Provider 与 AgentBrain 集成，在 `GLM_API_KEY` 存在时构建。

外部 LLM 是否真实可用取决于 API key、网络与相应配置。

### Voice Server

**未实现 Chat Engine。** 当前没有 `services/llm/`、`ChatService` 或 `POST /chat` route。Character Prompt 只可读取，尚未被消费。

### Frontend / Desktop

- Frontend 通过 `/api/chat`（Vite proxy 到 Backend `:8000/chat`）调用 Backend。
- Desktop Renderer 经 Preload `window.companion.sendChat()` 调用 Electron Main，再由 `BackendClient` 请求 Backend `/chat`。
- Desktop 麦克风识别成功后把文本填入聊天输入框，不自动发送。
- 只有由麦克风发起并由用户发送的该轮聊天回复会自动请求 TTS；纯文本输入只显示文字。

## 8. API Documentation

### 8.1 Companion Backend（默认 `http://127.0.0.1:8000`）

Backend 禁用了 Swagger、ReDoc 和 OpenAPI URL，以下契约来自 route 源码。

#### `GET /health`

用途：服务存活检查。

```json
{"status": "ok"}
```

#### `POST /chat`

请求：

```json
{
  "user_id": "desktop-user",
  "message": "你好",
  "conversation_id": "optional-existing-id"
}
```

响应：

```json
{
  "reply": "...",
  "conversation_id": "...",
  "avatar_state": {
    "status": "...",
    "expression": "...",
    "action": "..."
  },
  "voice_context": {
    "profile": {},
    "style": {}
  }
}
```

`voice_context` 是可选字段，未生成时从响应中省略。

### 8.2 Voice Server（默认 `http://127.0.0.1:8001`）

#### `GET /health`

```json
{
  "status": "ok",
  "service": "voice-server",
  "version": "0.64"
}
```

#### `GET /diagnostics`

返回服务 uptime 及 ASR provider/device/model/download/inference 诊断字段。具体模型字段取决于当前 ASR Provider 和初始化状态。

#### `POST /asr`

- Content-Type：`multipart/form-data`
- 字段：`audio`（必须具有 `audio/*` MIME type）
- 成功响应：`{"text": "识别文本"}`
- 可能状态：413（过大）、422（格式/音频错误）、503（模型不可用）、500（推理失败）。

#### `GET /voices`

返回 Voice 摘要：

```json
[
  {"id": "default", "name": "Default", "description": "默认陪伴声音"}
]
```

#### `GET /voices/{voice_id}/preview`

返回 `audio/wav`。不存在的声音返回 404；缺失 preview 时按声音懒生成并缓存。

#### `POST /tts`：标准 Provider 模式

不传 `voice_id`：

```json
{
  "text": "你好",
  "voice_profile": {"speaker_id": "optional"},
  "voice_style": {
    "speaking_rate": 0.5,
    "pitch": 0.5,
    "emotion_strength": 0.5,
    "tone": "neutral"
  }
}
```

`voice_profile` 和 `voice_style` 均可省略。成功返回 `audio/wav` bytes。当前 Mock Provider 接受但忽略风格；CosyVoice SFT Provider 使用 `speaker_id`，尚未把 style 映射为模型参数。

#### `POST /tts`：Voice Profile zero-shot 模式

传入 `voice_id`：

```json
{"text": "你好", "voice_id": "default"}
```

响应：

```json
{"audio_path": "D:/Projects/Companion/voice-server/output/default/<uuid>.wav"}
```

这是本地绝对文件路径响应，不是音频流。

#### `GET /characters`

返回角色摘要数组，包含 `id`、`name`、`description`、`voice_id`。

#### `GET /characters/{character_id}`

返回完整 Character JSON。角色不存在或路径非法返回 404；可见但配置损坏的角色返回 500。

#### `GET /characters/{character_id}/prompt`

```json
{
  "character_id": "momo",
  "system_prompt": "你是 Momo，一个 AI 陪伴伙伴。\n\n..."
}
```

Voice Server 当前没有 `/chat` API。

## 9. Data Flow

### 9.1 目录角色到 zero-shot 声音生成

当前不存在单一“character synthesize” API；客户端需要显式组合已有端点：

```text
GET /characters/{character_id}
  ↓
读取 character.voice_id
  ↓
POST /tts { text, voice_id }
  ↓
CosyVoiceProvider.generate(text, voice_id)
  ↓
VoiceManager.get_voice(voice_id)
  ↓
prompt.wav + prompt_text
  ↓
CosyVoice2 inference_zero_shot(stream=False)
  ↓
PCM 16-bit mono WAV
  ↓
output/{voice_id}/{uuid}.wav
  ↓
JSON { audio_path }
```

Persona Prompt 不参与这条语音生成链路。

### 9.2 Desktop 语音输入到陪伴回复

```text
MediaRecorder
  ↓ Audio Blob
Renderer VoiceSessionController
  ↓ Preload voice.transcribe()
Electron Main voice:transcribe
  ↓ multipart HTTP
Voice Server /asr → FunASR
  ↓ recognized text
Desktop chat input（用户可修改并手动发送）
  ↓ send-chat IPC
Backend /chat
  ↓ reply + optional voice_context
Desktop 显示文字
  ↓ 仅麦克风发起的该轮
voice:synthesize IPC → Voice Server /tts → WAV → AudioPlayer
```

TTS/播放失败采用 fail-open：文字回复仍保留。

## 10. Future Roadmap

下列能力可由当前边界扩展，但不是当前 Voice Server 的已实现功能：

- **Voice Server Chat Engine — Planned / Future**：将 Character、PersonaBuilder 与可替换 LLMProvider 连接，并提供 Chat API。
- **Character-aware synthesis endpoint — Planned / Future**：由服务端从 `character_id` 自动解析 `voice_id`；当前需要客户端组合调用。
- **统一 SFT 与 zero-shot TTS Runtime — Planned / Future**：当前两条 CosyVoice 路径独立。
- **Streaming ASR/TTS / WebSocket — Planned / Future**：当前只有整段 HTTP 上传和整段 WAV 输出。
- **Voice style model mapping — Planned / Future**：Backend 能生成 Voice Context，但 Voice Server 当前只完整消费 speaker，未实现情绪化声学参数映射。
- **Voice Server Character 与 Backend CompanionProfile 统一 — Planned / Future**：当前是两套独立配置边界。
- **Hardware adapters — Planned / Future**：`hardware/` 当前没有实现代码。
- **Mobile / Robot clients — Planned / Future**：架构文档中有愿景，当前仓库没有对应运行实现。
- **Character preview/UI selection — Planned / Future**：Voice API 已具备读取和试听能力，但现有 Desktop UI 未连接 Character API。

Backend 中的 Agent、Memory、Personality、Relationship、Emotion、Avatar 和 Voice Domain 已存在，不应在路线图中误标为未实现；后续工作主要是跨进程/客户端集成和生产 Provider 配置。

## 11. Development Notes

### 11.1 当前测试基线

2026-08-05 在当前工作区执行：

| 模块 | 命令 | 结果 |
| --- | --- | --- |
| Backend | `uv run pytest -q` | 850 passed, 1 skipped |
| Voice Server | `uv run pytest -q` | 225 passed, 1 skipped |
| Frontend | `npm test -- --run` | 26 passed |
| Desktop | `npm test -- --run` | 327 passed |

Backend 跳过项是未配置 `GLM_API_KEY` 的真实 GLM integration test；Voice Server 跳过项需要可选 FunASR 依赖和本地模型。两个 Python 测试套件均报告一条 Starlette TestClient/httpx 弃用警告。

### 11.2 环境依赖

- Backend：Python `>=3.12,<3.13`、FastAPI、Uvicorn、HTTPX、python-dotenv、SQLite（标准库）。
- Voice Server：Python `>=3.12,<3.13`、FastAPI、Uvicorn、python-multipart、torchaudio；FunASR/PyTorch 位于可选依赖组。
- CosyVoice zero-shot 本地验证还要求 CosyVoice 仓库可被 Python 导入、模型目录存在，并使用环境中已有的 `soundfile`、PyTorch 和 torchaudio。
- Desktop：Electron 43、Vue 3、Vite、Vitest；需要 Node/npm，并通过 `uv` 启动 Voice Server。
- Frontend：Vue 3、Vite、Vitest。

### 11.3 已知限制

- Voice Server 直接启动时 ASR/TTS 默认都是 Mock；Desktop 只自动覆盖 ASR 为 FunASR，没有自动设置 `TTS_PROVIDER=cosyvoice`。
- zero-shot Provider 的默认模型路径是本机路径 `D:/Projects/AI/Models/CosyVoice2-0.5B`，可通过 `COMPANION_COSYVOICE_MODEL_DIR` 覆盖。
- zero-shot `/tts` 返回服务器本地绝对路径，不适用于远程客户端。
- Preview 缓存和生成 WAV 位于工作区文件系统，没有清理策略。
- Character/Voice Profile 使用目录 JSON，没有数据库或热重载管理。
- Character Persona 还没有进入任何真实 LLM 请求。
- Hardware 模块尚未实现。
- 当前工作区包含未提交的 Voice Server 变更；本文描述这些实际存在的文件，而不仅是 Git HEAD。
