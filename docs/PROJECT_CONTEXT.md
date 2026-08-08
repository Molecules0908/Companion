# Companion Project Context

> 本文档是 Companion 项目的长期开发入口。新的 AI Agent、Codex 任务或人工开发者应先阅读本文，再根据任务进入对应领域文档与源码。
>
> 内容基于 2026-08-08 当前工作区的真实代码与现有文档。文中明确区分 **Current（已实现）**、**Design Complete（仅设计完成）** 和 **Future（规划）**。

## 1. Project Overview

### 1.1 Companion 是什么

Companion 是一个面向长期陪伴场景的本地优先 AI Companion 系统。它不是单一聊天机器人，而是由认知、表达和交互能力组成的分层系统：

```text
Cognitive Layer
Identity / Personality / Memory / Relationship / Emotion
        ↓
Runtime Layer
Context Assembly / Agent / Planning / Tools / Conversation
        ↓
Expression Layer
Voice / Avatar
        ↓
Interaction Layer
Desktop / Future Hardware
```

系统当前围绕以下长期能力演进：

- 以稳定身份和人格持续与用户交流；
- 保存并召回有价值的长期记忆；
- 维护按用户隔离的关系和 Companion 情绪状态；
- 通过语音输入、语音输出和 Avatar 表现形成更自然的交互；
- 从纯响应式聊天逐步发展为受控、低打扰的主动陪伴；
- 为未来实体设备和 Hardware Renderer 保留明确能力边界。

### 1.2 当前实现范围

当前仓库已经具备：

- Backend Agent Runtime、Conversation、Tool、Task 和 Context Assembly 基础；
- Canonical Companion Identity 与 Personality Context；
- SQLite 长期 Memory、Policy、Importance、query-aware Retrieval；
- SQLite Relationship、Emotion、Avatar 和 Backend Voice Context 基础；
- Proactive Trigger、Policy、Context、同步/异步 Generator 与 Fake Delivery 基础；
- FastAPI Voice Server、FunASR、CosyVoice2、Voice Profile 和声音试听能力；
- Electron Desktop、受控 preload IPC、麦克风输入、Voice Server 生命周期管理、音频播放和 Avatar Runtime Bridge；
- 独立 Vue Web Demo。

当前尚未完成：

- Proactive Scheduler、生产触发调度和真实 Delivery Adapter；
- Proactive State 的持久化 Repository Adapter 与进程重启恢复；
- 完整 Memory Lifecycle 生产服务；
- 统一的 Hardware Runtime；
- 自主 LLM 循环或不受控的后台 Agent。

### 1.3 长期目标

长期目标是形成可持续运行的 Living Companion：系统能够理解用户当前语境和长期历史，在明确边界、频率控制和用户授权下主动表达，并通过 Desktop、Voice、Avatar 与未来硬件呈现一致的 Companion 身份。

## 2. Current Architecture

### 2.1 Repository Structure

```text
Companion/
├── backend/       Python Backend 与 Agent Runtime
├── voice-server/  FastAPI 本地 ASR/TTS 能力服务
├── desktop/       Electron + Vue 桌面客户端
├── frontend/      Vue Web Demo
├── hardware/      Future Hardware 占位目录
└── docs/          跨模块架构与长期上下文文档
```

### 2.2 Backend

Backend 是 Companion 的认知与运行时核心，主要职责包括：

- Agent Runtime、Agent Loop、Tool Execution 和 Planning；
- Canonical Identity 与 Personality；
- Memory 创建、持久化、决策和召回；
- Relationship、Companion Emotion、Avatar State 和 Voice Context；
- Conversation 持久化与 Chat 事务边界；
- ContextAssembler 对 AgentContext 的统一装配；
- Proactive Behavior 的领域基础与上下文生成能力。

当前生产 Runtime Builder 已创建并注入 `ContextAssembler`。ConversationOrchestrator 仍保留旧上下文装配 fallback，作为迁移兼容路径。

### 2.3 Voice Server

Voice Server 是独立的本地语音能力服务，主要职责包括：

- FastAPI 服务与 health/diagnostics；
- `/asr` 语音识别；
- FunASR Provider、模型管理、设备选择和 benchmark；
- `/tts` 语音合成；
- Mock TTS 与 CosyVoice Provider；
- Voice Profile、`voice_id`、声音枚举和 preview 缓存；
- 当前目录驱动 Character/Persona 辅助接口。

Voice Server 不拥有 Backend Canonical Identity、Memory、Relationship、Emotion 或 Agent Runtime。其 Character 配置不是 Companion 身份真源。

### 2.4 Desktop

Desktop 是 Electron 交互客户端，主要职责包括：

- Electron Main、Renderer 和安全 preload 边界；
- Backend Chat HTTP Client 与 IPC；
- Voice Server 进程生命周期、健康检查和诊断；
- 麦克风录音、ASR 上传、TTS 请求和音频播放；
- Voice Session 状态与语音到聊天输入桥接；
- Avatar 展示、窗口状态和 Avatar Runtime IPC Bridge。

Renderer 不应直接访问 Backend/Voice Server URL、Node API 或 `ipcRenderer`。网络和进程控制属于 Electron Main。

### 2.5 Frontend

`frontend/` 是独立 Vue Web Demo，用于基础 Web 交互验证。它不是 Desktop Electron Runtime，也不是 Backend 或 Voice Server 的领域真源。

### 2.6 Hardware

`hardware/` 当前仅包含占位文件。统一硬件接口、设备生命周期、传感器、扬声器、显示与唤醒能力均属于 **Future**。

## 3. Domain Ownership

### 3.1 Single Source of Truth

| Domain | Canonical source | Ownership notes |
| --- | --- | --- |
| Identity | Backend `CompanionProfile` | Companion 是谁；唯一稳定身份真源 |
| Personality | `CompanionProfile` → `PersonalityContextBuilder` | 旧 `PersonalityProfile` 仅作为兼容 Adapter，不得成为平行来源 |
| Memory | Backend `app.memory` | 用户过去发生了什么；`app.core.memory`、`app.modules.memory` 为兼容层 |
| Relationship | Backend Relationship Domain / `RelationshipState` | 按 `user_id` 保存双方关系状态 |
| Companion Emotion | Backend `app.modules.emotion.EmotionState` | Companion 面向特定用户的长期状态；与用户情绪检测模型分离 |
| Voice capability | Voice Server Voice Profile / `voice_id` | 音色资源、prompt audio 与语音生成能力 |
| Voice reference/context | Backend Identity/Voice Domain | Backend 只保存轻量引用和生成上下文，不复制 Voice Profile 资源 |
| Avatar | Backend Avatar Domain / `AvatarState` | `avatar_id` 维度运行状态；Renderer 只消费状态，不是持久化真源 |
| Conversation | Backend Conversation Domain | 当前对话消息和会话历史 |
| Proactive operational state | Backend Proactive Domain | Domain models、Service 与 Repository contracts 已建立；持久化 Adapter 尚未实现，不得混入 Memory、Relationship 或 Emotion |

### 3.2 Identity 与 Runtime State 边界

```text
Static Identity
├── CompanionProfile
├── Personality
├── Behavior Rules
├── VoiceReference
└── AvatarReference

User-scoped Runtime State
├── Memory
├── RelationshipState
├── Companion EmotionState
└── Conversation
```

- Identity 回答：“Companion 是谁？”
- Memory 回答：“用户过去发生了什么？”
- Relationship 回答：“双方关系如何变化？”
- Emotion 回答：“Companion 面向该用户当前是什么状态？”
- Conversation 回答：“现在正在说什么？”

这些领域在运行时组合，但不能合并为一个持久化模型。

### 3.3 Voice 与 Identity 边界

Backend Identity 可以持有 `VoiceReference`，其中 `voice_id` 指向 Voice Server 命名空间。Backend 不复制 prompt WAV、模型路径或 Voice Profile 资源。Voice Server 不应扩展为完整人格、Memory 或 Agent 服务。

### 3.4 Avatar 与 Identity 边界

Backend Identity 可以持有 `AvatarReference`。Avatar Profile 描述静态资源定义，`AvatarState` 描述当前表现状态。Desktop Renderer 和未来 Hardware Adapter 只能消费统一 Avatar State，不得创建平行持久化状态源。

## 4. Completed Capabilities

### 4.1 Identity — Current

- `CompanionProfile`：Canonical Identity；
- `VoiceReference` 和 `AvatarReference`：轻量能力引用；
- `SQLiteCompanionStore`：兼容旧数据库的 Profile 持久化；
- `PersonalityContextBuilder`：从 Profile 构造结构化人格上下文；
- `IdentityResolver`：将 `companion_id` 解析为 `ResolvedIdentity`；
- 旧 Personality Profile 通过 Adapter 保持兼容。

### 4.2 Memory — Current

- 不可变 `Memory` Entity；
- `MemoryRepository` 与 `SQLiteMemoryRepository`；
- `MemoryService` 与 `AgentMemoryProvider`；
- `MemoryIntelligenceService`；
- `MemoryPolicy`、不可变 `MemoryDecision` 和 importance evaluator；
- `MemoryRetriever`：keyword、importance、recency、type weight 排序；
- ContextAssembler 通过 Provider 使用 query-aware `retrieve()`；
- `retrieve_all()` 保留兼容。

### 4.3 Memory Lifecycle — Design Complete

`MEMORY_LIFECYCLE_ARCHITECTURE.md` 已完成 Metadata-first 设计，包括：

- ACTIVE、SUPERSEDED、EXPIRED、ARCHIVED；
- exact match、`subject_key` 和 Future semantic similarity；
- 冲突保留历史；
- 分类 Aging 和 Capacity Management。

这些生命周期状态和维护服务尚未成为生产实现，不应描述为已运行能力。

### 4.4 Context — Current

- `ContextAssembler` 已实现并由默认 Runtime Builder 注入；
- ContextAssembler 通过 Provider 读取 Personality、Memory、Relationship、Emotion 和 Conversation；
- 输出既有 `AgentContext`，不创建第二套 Agent Context；
- Prompt Formatter 继续负责格式化；
- ConversationOrchestrator 保留旧 fallback 以维持迁移兼容。

### 4.5 Relationship — Current

- 不可变 `RelationshipState`；
- 独立 `RelationshipRepository` / SQLite 实现；
- `RelationshipProvider` 只读；
- `RelationshipService` 负责更新和持久化；
- 只有 Assistant 回复成功并保存后才记录互动；
- 更新失败 fail-open，不影响 Chat。

### 4.6 Emotion — Current

- `app.modules.emotion.EmotionState` 是按用户隔离的 Companion 长期情绪状态；
- EmotionProvider、Policy、ContextBuilder、Service 和 SQLite Repository；
- 请求级 Candidate 机制；
- Candidate 在 Agent 生成期间进入 Context；
- 只有 Assistant 消息保存成功后才提交；
- `app.core.emotion.EmotionState` 保持用户情绪检测职责，不参与 Companion Emotion 持久化。

### 4.7 Avatar — Current Foundation

- 统一 `app.core.avatar.AvatarState`；
- `avatar_id`、visibility、updated_at 和兼容 expression/action 视图；
- Avatar Profile、Provider、Service、SQLite Repository；
- Expression Policy 与请求级 Candidate；
- Desktop Avatar Runtime Snapshot 和 IPC Bridge。

Avatar 与真实资产渲染、硬件表现的完整统一仍在演进。

### 4.8 Voice — Current

- Voice Server FunASR ASR 与模型管理；
- CosyVoice2 zero-shot/SFT 相关 Provider 边界；
- VoiceManager 与目录驱动 Voice Profiles；
- `/voices`、preview 缓存和兼容 `/tts`；
- Desktop ASR/TTS IPC 和 AudioPlayer；
- Backend VoiceProfile、VoiceStyle、VoiceContext 和轻量引用基础。

Voice Server Character/Persona API 已存在，但不进入 Backend Canonical Identity Runtime。

### 4.9 Proactive — Current Runtime Foundation

当前已实现：

- `TriggerSignal` 与 TIME/MEMORY/RELATIONSHIP/EMOTION 类型；
- Memory、Relationship、Emotion Trigger Sources；
- 确定性 `ProactivePolicy` 与 priority/silent 规则；
- `ProactiveDecision`；
- `ProactiveEngine.handle()` 同步兼容路径；
- `ProactiveContext` 与异步 `ProactiveContextBuilder`；
- 同步 `FakeProactiveGenerator`；
- `AsyncProactiveMessageGenerator` 与 `LLMProactiveGenerator`；
- 固定 proactive prompt；
- `ProactiveEngine.handle_contextual()` 同步/异步 Generator 兼容；
- `ProactiveMessageDeliveryPort` 与测试用 `FakeDelivery`；
- `ProactivePreference`、`ProactiveRuntimeState` 与 `ProactiveDeliveryRecord`；
- consent、quiet hours、cooldown、budget、idempotency、lease 与 Delivery transition 规则；
- 独立 `ProactiveRuntime` 与显式 `submit(trigger)` ingress；
- `CompanionRuntime.submit_proactive()` 与生产 Runtime Builder 可选装配；
- 默认关闭、显式 Delivery/State Repository 注入和 Proactive failure isolation；
- 结构化 `reason_code`、`context_hint` 与 subject reference 生产 ingress。

当前尚未实现或装配：

- Scheduler；
- 真实 Desktop/Hardware Delivery Adapter；
- Proactive Preference/Runtime/Delivery State 的持久化 Adapter；
- 用户设置 API/UI 与进程重启恢复；
- Push、Notification 或 Hardware wake-up。

因此当前生产系统仍以响应式 Chat 为主。Proactive 已成为可显式启用和提交 Trigger 的生产 Runtime capability，但没有 Scheduler、durable State Adapter 或真实 Delivery，不会自行运行，也尚未形成最终用户主动陪伴闭环。

## 5. Current Runtime Flow

### 5.1 Chat Runtime

```text
User
  ↓
Desktop / API
  ↓
ChatService
  ├── persist User Message
  ├── compatibility Memory extraction
  ├── bind request execution contexts
  ↓
AgentController / Agent Runtime
  ↓
ConversationOrchestrator
  ↓
ContextAssembler
  ├── Personality Provider
  ├── AgentMemoryProvider → MemoryRetriever
  ├── RelationshipProvider
  ├── EmotionProvider + request Candidate
  └── ConversationProvider
  ↓
AgentContext
  ↓
Prompt Formatter
  ↓
LLM / Tool Loop
  ↓
Assistant Response
  ↓
ChatService
  ├── persist Assistant Message
  ├── update Relationship
  ├── commit Emotion Candidate
  └── commit Avatar Candidate
```

失败边界：LLM 或 Assistant 消息保存失败时，不应提交 Relationship、Companion Emotion 或 Avatar Candidate。可选状态更新失败采用 fail-open，不覆盖已生成的文字回复。

### 5.2 Voice Input and Output

```text
Microphone
  ↓
Desktop Renderer MediaRecorder
  ↓
Preload Voice API
  ↓
Electron Main IPC
  ↓
Voice Server /asr
  ↓
FunASR
  ↓
Recognized Text
  ↓
Backend Chat Runtime
  ↓
Assistant Text
  ↓ microphone-originated turn only
Voice Server /tts
  ↓
Desktop AudioPlayer
```

文字输入默认只显示文字；麦克风发起的轮次可自动进行 TTS。TTS 失败不应影响 Chat、Memory、Relationship、Emotion 或 Avatar 的既有结果。

### 5.3 Proactive Runtime

已实现、可显式调用并可由生产 Composition Root 装配的流程：

```text
TriggerSignal
  ↓
ProactiveRuntime.submit()
  ├── consent / quiet hours
  ├── cooldown / budget
  ├── idempotency / lease
  └── Delivery Record
  ↓
ProactivePolicy
  ↓ allowed
ProactiveContextBuilder
  ├── IdentityResolver
  ├── MemoryProvider.retrieve(context_hint / reason_code)
  ├── RelationshipProvider
  └── EmotionProvider
  ↓
ProactiveContext
  ↓
FakeProactiveGenerator or LLMProactiveGenerator
  ↓
ProactiveMessage
  ↓
ProactiveMessageDeliveryPort
```

当前生产缺少 Scheduler、持久化 Proactive State Adapter 和真实 Delivery，因此该流程只能通过显式 ingress 运行，不会自行调度。

## 6. Current Development Stage

### Companion v0.5 — Living Companion

当前阶段名称：**Companion v0.5 / Living Companion**。

该阶段不是版本号回退，而是跨此前 Foundation 模块后的产品能力阶段归纳。目标是把已经存在的领域基础组合为受控的长期陪伴行为。

核心目标：

1. **主动发现**：从时间、重要 Memory、Relationship 和 Emotion 中发现值得关注的信号；
2. **上下文理解**：通过 Identity、Memory、Relationship、Emotion 和 Conversation 理解触发原因；
3. **主动表达**：生成符合人格、自然温暖且不过度打扰的消息；
4. **反馈学习**：未来根据用户响应调整触发、频率和相关性策略，同时保持领域真源清晰。

当前完成度：

| 能力 | 状态 |
| --- | --- |
| 主动发现的 Trigger Source 基础 | Current |
| 上下文聚合与 LLM Generator | Current，已由可选 Proactive Runtime 装配 |
| 主动表达 Delivery Port | Current interface / Fake only |
| 显式 Trigger ingress | Current |
| Proactive Runtime composition | Current，默认关闭且要求显式 Adapter |
| Frequency Control 与用户授权 Domain | Current foundation / durable Adapter Future |
| Scheduler | Future |
| 反馈学习闭环 | Future |
| Desktop/Hardware 主动投递 | Future |

## 7. Architecture Rules

### 7.1 Required Rules

#### Single Source of Truth

- Companion Identity 只来自 `CompanionProfile`；
- Memory 只以 `app.memory` 为生产真源；
- Relationship、Emotion、Avatar 分别维护自己的状态；
- Voice Server Voice Profile 只管理声音能力资源；
- Runtime Context 是聚合视图，不是新的持久化来源。

#### Domain Boundary

- 每个 Domain 只管理自己的数据和状态转换；
- Agent、Renderer、Voice Server 不得直接修改其他 Domain 的持久化状态；
- 跨域行为通过 Provider、Service、Builder、Policy 和 Port 组合；
- 可选能力失败不得破坏核心 Chat 结果。

#### Provider / Builder Pattern

- Provider 负责读取或能力调用；
- Repository 只位于所属 Domain 内部；
- Builder 负责构造不可变 Runtime Context；
- Policy 负责确定性决策；
- Service 负责状态更新与持久化事务；
- Port 隔离外部交互实现。

#### Runtime Context Assembly

- ContextAssembler 是默认 AgentContext 装配入口；
- Prompt Formatter 只负责格式化，不读取 Repository；
- AgentController 不直接依赖 Memory、Relationship、Emotion 等业务 Repository；
- Request Candidate 只能在所属请求生命周期内存在；
- 状态提交必须服从明确成功边界。

### 7.2 Forbidden Patterns

禁止：

- 创建重复 Domain 或第二套同义状态模型；
- 创建平行 Identity 或让 Voice Server Character 成为身份真源；
- 创建平行 Memory 存储/检索路径并长期共存；
- 将 Relationship 或 Emotion 当普通 Memory 保存；
- 让 Voice Server 拥有完整人格、Memory、Relationship 或 Agent；
- 让 Desktop Renderer 绕过 Electron Main 直接访问 Backend/Voice Server；
- 在 ContextAssembler、Prompt Formatter 或 Generator 中访问数据库；
- 让 Trigger Source 负责 Decision、Delivery 或调度；
- 在没有频率控制和用户授权时启用生产主动消息；
- 使用失败 fallback 伪装真实模型或真实上下文执行成功。

### 7.3 Change Discipline

- 修改前先读取当前代码与相关设计文档；
- 保持旧接口兼容，除非任务明确批准迁移；
- 新行为优先 TDD；
- 不把 Future 文档描述为 Current 实现；
- 工作区可能存在其他未提交改动，必须保留并避免覆盖；
- 未经明确要求不得 commit、push 或创建 PR。

## 8. Important Documents

### 8.1 Cross-project entry documents

| Document | Purpose |
| --- | --- |
| `docs/PROJECT_CONTEXT.md` | 本文档；未来开发入口与长期上下文 |
| `docs/COMPANION_ARCHITECTURE.md` | 当前仓库整体架构、API 和数据流 |
| `docs/IDENTITY_ARCHITECTURE.md` | Backend Canonical Identity 与 Voice Character 边界 |
| `docs/IDENTITY_REFERENCE_SCHEMA_V0.1.md` | Voice/Avatar 轻量引用 Schema |
| `docs/AGENT_CONTEXT_ARCHITECTURE.md` | AgentContext 当前装配与 Future ContextAssembler 设计背景 |
| `docs/AGENT_CONTEXT_LIFECYCLE.md` | AgentContext 请求生命周期与持久化边界 |
| `docs/MEMORY_ARCHITECTURE.md` | 当前 Memory 双路径、生产真源和迁移建议 |
| `docs/MEMORY_LIFECYCLE_ARCHITECTURE.md` | Metadata-first Memory Lifecycle 设计 |
| `docs/PROACTIVE_BEHAVIOR_ARCHITECTURE.md` | Proactive Trigger、Decision、Generation 和 Delivery 架构 |
| `docs/architecture.md` | 早期项目架构记录；使用前需与当前代码和新文档核对 |

### 8.2 Backend domain documents

位于 `backend/docs/`：

- `conversation-orchestrator.md`；
- `v0.76-memory-foundation-design.md` / `plan.md`；
- `v0.76-memory-system-design.md` / `plan.md`；
- `v0.77-memory-intelligence-design.md` / `plan.md`；
- `v0.79-personality-foundation-design.md` / `plan.md`；
- `v0.80-relationship-foundation-design.md` / `plan.md`；
- `v0.81-emotion-foundation-design.md` / `plan.md`；
- `v0.82-avatar-foundation-design.md` / `plan.md`；
- `v0.83-real-voice-foundation-design.md` / `plan.md`。

这些文档记录领域形成过程。若文档与当前代码不一致，以当前代码、测试和较新的根目录架构文档为准。

### 8.3 Voice Server documents

位于 `voice-server/docs/`：

- v0.62 Local Voice Server；
- v0.63 Lifecycle & Health；
- v0.64 Observability；
- v0.65 Real ASR；
- v0.66 Model Provisioning；
- v0.67 ASR Benchmark；
- v0.68 FunASR Hardware Validation；
- v0.78 Voice Output Foundation；
- v0.83.5 Real TTS Provider。

### 8.4 Desktop documents

位于 `desktop/docs/`，覆盖：

- Desktop Shell、窗口和生命周期；
- Avatar Renderer、Effect Event、Runtime Snapshot 与 IPC；
- Voice Foundation、Voice Client、Microphone Input 和 Pipeline Integration；
- Voice Server Production Config；
- Voice-to-Chat Bridge；
- Voice Output Foundation。

### 8.5 Reading order for new tasks

建议顺序：

1. `docs/PROJECT_CONTEXT.md`；
2. `docs/COMPANION_ARCHITECTURE.md`；
3. 与任务相关的 Domain architecture 文档；
4. 对应模块当前源码；
5. 对应测试；
6. Git 状态与未提交 diff。

## 9. Current Development Priorities

基于当前架构，下一阶段优先级应围绕 Living Companion 的生产闭环，而不是继续创建平行模型：

1. 为 Proactive Runtime 设计生产 Composition Root，但保持默认关闭；
2. 建立手动/测试 Trigger ingress 和确定性频率策略；
3. 在用户授权、静默时段和幂等约束明确后实现第一个 Delivery Adapter；
4. 将 Memory Lifecycle 从设计逐步迁移为 lifecycle-aware active view；
5. 统一并收敛 Memory 的双提取路径；
6. 建立主动消息反馈信号，但不把运营状态混入 Memory/Relationship/Emotion；
7. 最后再扩展 Desktop 通知或 Hardware Interaction。

任何后续实现都必须维持以下总边界：

```text
Backend owns cognition and canonical identity
Voice Server owns voice capability
Desktop owns safe user interaction
Avatar owns presentation state
Hardware remains an adapter target
```
