# Companion Identity Reference Schema v0.1

> 状态：Architecture Design  
> 基准：2026-08-05 当前工作区  
> 说明：本文严格区分 **Current**（当前代码已存在）与 **Future**（规划设计）。本文不代表 Schema 已经在源码或数据库中实现。

## 1. Purpose

Companion 当前已经具备 Backend Identity、Personality、Voice Context 和 Avatar Domain，但这些能力还没有通过一个统一的引用 Schema 关联起来。

Identity Reference Schema v0.1 的目标是定义：

- 一个 Companion 的稳定身份由哪些内容组成。
- Backend 如何引用 Voice Server 中的声音能力。
- Backend 如何引用 Avatar Domain 中的 Avatar 定义。
- 哪些数据属于 Identity，哪些数据只能在请求运行时组合。
- 各服务对数据和资源的所有权边界。

本设计采用方案 A：**内嵌身份定义 + 轻量能力引用**。

```text
Companion Identity
├── Profile                  # 内嵌
├── Personality              # 内嵌
├── Behavior Rules           # 内嵌
├── Voice Reference          # 仅引用
└── Avatar Reference         # 仅引用
```

Identity 不复制 Voice Profile、Avatar Profile、音频资源、模型路径或渲染资源。

## 2. Current Architecture Analysis

### 2.1 Backend Identity — Current

#### CompanionProfile

当前 Canonical Identity 模型位于：

```text
backend/app/core/companion/models.py
```

`CompanionProfile` 是不可变数据对象，当前字段包括：

| 字段 | 当前来源 | 当前用途 |
| --- | --- | --- |
| `companion_id` | `CompanionProfile`，默认 UUID | Backend Companion Identity 主键 |
| `name` | `CompanionProfile` | Companion 展示名称和 Personality Context |
| `identity` | `CompanionProfile` | Companion 身份描述 |
| `personality` | `CompanionProfile` | 兼容性人格描述字符串 |
| `traits` | `PersonalityTraits` | warmth、humor、curiosity、patience、formality 数值人格参数 |
| `speaking_style` | `CompanionProfile` | 兼容性说话风格字符串 |
| `style` | `SpeakingStyle` | tone、response length、emoji usage、formality |
| `behavior_rules` | `CompanionProfile` | Companion 稳定行为规则 |
| `preferences` | `CompanionProfile` | Companion 自身偏好 |
| `created_at` / `updated_at` | `CompanionProfile` | UTC 创建和更新时间 |

当前持久化边界：

```text
CompanionProfile
  ↓
CompanionService
  ↓
CompanionStore Protocol
  ↓
SQLiteCompanionStore
  ↓
backend/data/companion.db
```

因此，当前 Backend 已经具备稳定 Identity 模型和可替换 Store 边界。

#### PersonalityProvider

位置：

```text
backend/app/modules/personality/provider.py
```

当前作用：

- 从 `CompanionService` 获取默认 `CompanionProfile`。
- 当默认 Profile 不存在时，通过 Service 创建默认 Companion。
- 向 Conversation Runtime 提供统一 Personality 读取接口。
- 兼容旧 Personality Service 时，通过 `LegacyPersonalityAdapter` 转换为 `CompanionProfile`。

`get_personality(user_id)` 当前不会按用户返回不同人格；它丢弃 `user_id` 并读取默认 Companion Profile。这符合“Companion Identity 与用户状态分离”的当前设计。

#### PersonalityContextBuilder

位置：

```text
backend/app/modules/personality/context.py
```

当前作用：

```text
CompanionProfile
  ↓
PersonalityContextBuilder
  ↓
PersonalityContext
  ↓
Agent Context formatter
```

它把 `name`、`identity`、description、traits、speaking style、behavior rules 和 preferences 转换为结构化 Runtime Context。它不负责数据库读取，也不直接调用 LLM。

#### 旧 PersonalityProfile

`backend/app/modules/personality/profile.py` 中的旧 `PersonalityProfile` 仍然存在，但当前只作为兼容数据结构：

- 旧 JSON Loader 可以读取它。
- `LegacyPersonalityAdapter` 可以把它转换为 `CompanionProfile`。
- 当前 Agent Runtime 依赖 `CompanionProfile`，不同时合并两套人格来源。

### 2.2 Backend Voice Context — Current

位置：

```text
backend/app/core/voice/models.py
backend/app/modules/voice/
```

当前已有：

- `VoiceProfile`
  - `voice_id`
  - `name`
  - `provider_type`
  - `language`
  - `speaker_id`
  - `style_config`
- `VoiceStyle`
  - `speaking_rate`
  - `pitch`
  - `emotion_strength`
  - `tone`
- `VoiceContext`
  - `profile`
  - `style`
- `VoiceRepository` Protocol。
- `SQLiteVoiceRepository`。
- `VoiceProfileProvider`。
- `VoiceStylePolicy`。

Backend Runtime 通过 `settings.voice_id` 选择当前 Voice Profile，并在请求期间结合 Personality 与 Emotion 产生可选 `VoiceContext`。`POST /chat` 可以返回该 Context，Desktop 将其透传给 Voice Server `/tts`。

当前缺口：`voice_id` 由 Runtime Settings 选择，尚未作为 `CompanionProfile` 的显式引用字段。

### 2.3 Backend Avatar Domain — Current

当前 Avatar 并非纯规划，Backend 已有完整基础实现：

```text
backend/app/core/avatar/
backend/app/modules/avatar/
```

#### AvatarProfile

`AvatarProfile` 是 Renderer-independent 静态定义：

| 字段 | 当前用途 |
| --- | --- |
| `avatar_id` | Avatar 命名空间中的主键 |
| `name` | Avatar 名称 |
| `avatar_type` | 资源/渲染类型，如 `sprite-2d` |
| `asset_reference` | Renderer 可解释的资产引用 |
| `expression_set` | 支持的表情集合 |
| `animation_set` | 支持的动画集合 |
| `companion_id` | 可选 Companion 关联 |

#### AvatarState

`AvatarState` 是当前表现状态：

- `avatar_id`
- `status`
- `expression`
- `action`
- `visibility`
- `updated_at`

当前还包括：

- `AvatarRepository` / `SQLiteAvatarRepository`。
- `AvatarProvider`。
- `AvatarService`。
- `ExpressionPolicy`。
- 请求级 Candidate Avatar Context 和成功回复后的提交边界。

当前 Runtime 使用 `settings.avatar_id` 选择 Avatar。虽然 `AvatarProfile` 已提供可选 `companion_id`，但 `CompanionProfile` 本身没有显式 `avatar_reference` 字段。

Desktop 已有 `CompanionAvatar.vue` 和 Avatar Runtime Store/IPC/Effect Controller，能够显示 Avatar 状态。统一的、由 Canonical Identity Reference 驱动的跨 Renderer 集成仍是 **Future**。

### 2.4 Current reference selection

当前 Backend 的三个选择点彼此独立：

```text
Companion identity  ← SQLiteCompanionStore default profile
Voice selection     ← Settings.voice_id (default: "default")
Avatar selection    ← Settings.avatar_id (default: "default")
```

代码没有一个统一对象声明：某个 `companion_id` 应使用哪个 `voice_id` 和 `avatar_id`。

## 3. Current Voice Reference Analysis

### 3.1 Voice Server Voice Profile — Current

Voice Server 的真实 Voice Profile 是目录和 JSON 配置：

```text
voice-server/voices/{voice_id}/
├── config.json
├── prompt.wav
└── preview.wav       # 可选缓存
```

配置字段：

```json
{
  "id": "test_voice",
  "name": "我的声音",
  "description": "用户自定义声音测试",
  "prompt_audio": "prompt.wav",
  "prompt_text": "你好，我是你的AI伙伴，很高兴认识你。"
}
```

### 3.2 VoiceManager — Current

`voice-server/managers/voice_manager.py` 当前负责：

- 校验 `voice_id` 路径安全。
- 从 `voices/{voice_id}/config.json` 读取 Voice Profile。
- 要求配置 ID 与目录名一致。
- 将 `prompt_audio` 限制在当前 Voice 目录。
- 验证 prompt WAV 存在。
- 返回 Voice 完整配置或摘要列表。
- 查询稳定 preview 缓存路径。

### 3.3 Current meaning of voice_id

在 Voice Server 中，`voice_id` 当前表示：

> Voice Server 本地声音能力目录的稳定标识。

它解析到：

- Voice Profile 元数据。
- zero-shot 参考音频。
- zero-shot 参考文本。
- 可选 preview WAV。
- 生成输出目录 `output/{voice_id}/`。

它不表示：

- Backend `companion_id`。
- 用户 ID。
- 模型文件路径。
- 完整 Personality。
- Memory、Relationship 或 Emotion。

### 3.4 Backend reference usage — Future

Identity Reference Schema v0.1 规划由 Backend 保存：

```json
{
  "voice_reference": {
    "voice_id": "test_voice",
    "provider": "cosyvoice"
  }
}
```

Backend 只保存轻量引用。Voice Server 继续解析 `voice_id` 到具体 prompt、speaker、模型和音频资源。

该引用尚未加入当前 `CompanionProfile`，因此属于 **Future**。

## 4. Current Avatar Reference Analysis

### 4.1 Existing implementation — Current

当前已有：

- Backend `AvatarProfile` 静态资源定义。
- Backend `AvatarState` 运行状态。
- SQLite Avatar Profile/State Repository。
- Avatar Provider、Service 和 Expression Policy。
- 请求级 Candidate Avatar 事务边界。
- Desktop Avatar Renderer、Runtime Store、Effect Event 和只读 IPC Mirror。

### 4.2 Current reference gap

当前 Avatar 选择由 Backend `AVATAR_ID`/`settings.avatar_id` 完成。`AvatarProfile.companion_id` 是可选反向关联，但没有 Canonical Identity Schema 把 `avatar_id` 作为 Companion 的显式引用。

当前也没有 API 让 Client 通过 `companion_id` 解析 Avatar Profile。

### 4.3 Planned reference — Future

```json
{
  "avatar_reference": {
    "avatar_id": "momo"
  }
}
```

该结构仅保存 Avatar 命名空间 ID，不复制 `asset_reference`、expression set、animation set 或运行状态。

外部 Hardware Renderer、机器人 Renderer 和统一 Identity-aware Renderer resolution 属于 **Future**。现有 Desktop sprite renderer 不应被误标为未实现。

## 5. Proposed Identity Reference Schema — Future

### 5.1 Canonical JSON shape

```json
{
  "schema_version": "0.1",
  "companion_id": "momo",
  "profile": {
    "name": "Momo",
    "identity": "可爱的 AI 陪伴伙伴"
  },
  "personality": {
    "traits": {},
    "speaking_style": {},
    "preferences": []
  },
  "voice_reference": {
    "voice_id": "test_voice",
    "provider": "cosyvoice"
  },
  "avatar_reference": {
    "avatar_id": "momo"
  },
  "behavior_rules": []
}
```

此 JSON 是 **Future Schema**，当前没有对应 `CompanionIdentity` 类、数据库表或 HTTP API。

### 5.2 Schema field responsibilities

#### schema_version

- 类型：string。
- v0.1 固定为 `"0.1"`。
- 表示 Identity 文档结构版本，不表示 Companion 内容版本。
- Future migration 必须显式识别该值，不应猜测 Schema。

#### companion_id

- 类型：非空 string。
- 所有者：Backend。
- 职责：Canonical Companion Identity 主键。
- 不得隐式等于 `voice_id`、`avatar_id` 或 `user_id`。
- Future 应映射到当前 `CompanionProfile.companion_id`。

#### profile

- 所有者：Backend。
- 包含稳定展示与身份描述。
- `name` 对应当前 `CompanionProfile.name`。
- `identity` 对应当前 `CompanionProfile.identity`。
- 不包含运行状态或能力资源。

#### personality

- 所有者：Backend。
- `traits` 对应结构化 PersonalityTraits。
- `speaking_style` 对应结构化 SpeakingStyle。
- `preferences` 对应 Companion 自身偏好。
- 不保存用户偏好；用户偏好属于 Memory/User Context。
- 不直接保存 Voice Server Character Persona。

v0.1 示例保留空对象，以表达结构边界。Future 实现应基于当前 Backend 类型定义具体字段，而不是使用任意 JSON。

#### voice_reference

- 所有者：引用由 Backend 保存；目标能力由 Voice Server 管理。
- 不复制 Voice Profile。
- 可为空的策略尚未在 v0.1 中定义；Future 实现时需要明确是否必填。

##### voice_id

- 类型：非空 string。
- 命名空间：Voice Server Voice Profile。
- 目标：`VoiceManager.get_voice(voice_id)` 可解析的能力 ID。
- 不等于 `companion_id`。
- 不包含模型、prompt 或 speaker 详情。

##### provider

- 类型：非空 string。
- 职责：能力路由提示，例如 `cosyvoice`。
- 不是完整 Provider 配置。
- 不允许包含：
  - 模型路径。
  - prompt WAV 路径。
  - prompt text。
  - speaker 资源详情。
  - CUDA device。
  - API secret。
- Voice Server 仍负责把 provider/voice ID 解析为实际推理资源。

#### avatar_reference

- 引用由 Backend 保存；Avatar Domain 管理目标 Profile/State。
- 不复制 Avatar Profile 或 Avatar State。

##### avatar_id

- 类型：非空 string。
- 命名空间：Avatar Domain。
- 目标：`AvatarRepository` 可解析的 Avatar Profile ID。
- 不等于 `companion_id`。
- 不包含 asset path、expression、animation 或 visibility。

#### behavior_rules

- 类型：字符串数组。
- 所有者：Backend Identity。
- 对应当前 `CompanionProfile.behavior_rules`。
- 描述 Companion 稳定行为倾向。
- 不保存工具执行状态、规划步骤或用户交互历史。

### 5.3 What Identity deliberately does not contain

Identity v0.1 不包含：

- Voice Profile 完整对象。
- Avatar Profile 完整对象。
- AvatarState。
- 音频 bytes、prompt WAV 或 preview WAV。
- 模型路径、权重、CUDA 配置。
- Memory records。
- RelationshipState。
- Companion EmotionState。
- Conversation history。
- Agent execution state。
- Tool/Planning runtime state。

## 6. Ownership Boundary

### 6.1 Backend owns — Current and Future

Backend 当前已拥有：

- `CompanionProfile` 和 Personality。
- Memory Repository 与检索/生命周期。
- RelationshipState 与 Repository。
- Companion EmotionState 与 Candidate/commit 边界。
- Agent Runtime、Context、Tool、Planning 和 Conversation。
- Backend VoiceProfile/VoiceStyle Context。
- Avatar Domain 基础模型和 Repository。

Future 中 Backend 还应拥有：

- Canonical `CompanionIdentity` Schema。
- `companion_id → voice_reference`。
- `companion_id → avatar_reference`。
- Identity Schema versioning 和 migration。

### 6.2 Voice Server owns — Current and Future

Voice Server 当前拥有：

- ASR Runtime、FunASR 和模型管理。
- TTS Runtime、Mock/SFT Provider。
- CosyVoice2 zero-shot Provider。
- VoiceManager 与目录 Voice Profiles。
- prompt audio、preview cache 和生成音频。

Future 中 Voice Server 应保持为能力服务：

- 解析 `voice_id`。
- 管理声音/模型资源。
- 执行 ASR/TTS。
- 返回音频或语音结果。

Voice Server 不拥有完整 Companion Identity、Personality、Memory、Relationship 或 Emotion。

### 6.3 Avatar Domain owns — Current and Future

Avatar Domain 当前拥有：

- AvatarProfile。
- AvatarState。
- Avatar Repository/Provider/Service。
- Expression Policy 和请求级 Candidate State。

Desktop 当前拥有一个具体 Renderer 实现。

Future Avatar Domain 应拥有：

- Avatar asset catalog。
- expression/animation capability。
- Renderer-neutral state contract。
- Desktop/Hardware Renderer adapters。

Avatar Domain 不拥有 Canonical Companion Identity。

### 6.4 Ownership matrix

| 数据/能力 | Backend | Voice Server | Avatar Domain |
| --- | --- | --- | --- |
| Companion Identity | Owns | No | No |
| Personality | Owns | No | No |
| Memory | Owns | No | No |
| Relationship | Owns | No | No |
| Companion Emotion | Owns | No | Consumes derived expression only |
| Voice reference | Owns reference | Resolves target | No |
| Voice Profile assets | References | Owns | No |
| ASR/TTS | Orchestrates/consumes | Owns | No |
| Avatar reference | Owns reference | No | Resolves target |
| Avatar Profile/State | References/coordinates | No | Owns |
| Agent Runtime | Owns | No | No |

## 7. Runtime Context

### 7.1 Static Identity versus dynamic context

```text
Static / Stable
Companion Identity
├── Profile
├── Personality
├── Behavior Rules
├── Voice Reference
└── Avatar Reference

Dynamic / User-scoped
Runtime Context
├── User Context
├── Memory
├── Relationship
├── Companion Emotion toward user
├── Conversation History
└── Current Task/Tool state
```

#### Memory is not Identity

Memory 保存用户事实、偏好、经历和对话提取结果。它具有独立 Repository、importance 和生命周期，不应复制进 Identity。

#### Relationship is not Identity

Relationship 按 `user_id` 保存 familiarity、trust、affection 和 interaction count。它描述双方关系状态，而不是 Companion 是谁。

#### Emotion is not Identity

Companion Emotion 按 `user_id` 保存当前长期状态，并在请求中产生 Candidate。它会影响表达，但不是静态人格定义。

### 7.2 Future Agent context composition

```text
Load CompanionIdentity(companion_id)
  ├── Profile
  ├── Personality
  ├── Behavior Rules
  ├── Voice Reference
  └── Avatar Reference

Load user-scoped runtime state(user_id)
  ├── User Context
  ├── Memory
  ├── Relationship
  └── Emotion

Identity + User Context + Memory + Relationship + Emotion
  ↓
Agent Context
  ↓
LLM / Tools / Planning
```

这一统一组合流程属于 **Future**。当前 Backend 已经组合大部分 Context，但还没有单一 `CompanionIdentity` 对象承载 Voice/Avatar Reference。

## 8. Runtime Flow

### 8.1 Current flow

```text
User
  ↓
Backend /chat
  ↓
Default CompanionProfile
  + independently configured voice_id
  + independently configured avatar_id
  ↓
Agent Runtime
  ↓
Text + optional VoiceContext + AvatarState
  ↓
Desktop
  ├── Render Avatar
  └── Voice Server /tts
```

当前三个 ID 并不来自统一 Identity record。

### 8.2 Target flow — Future

```text
User selects/uses companion_id
  ↓
Backend Identity Repository
  ↓
Load CompanionIdentity
  ├── Profile + Personality + Behavior
  ├── voice_reference.voice_id
  └── avatar_reference.avatar_id
  ↓
Combine user-scoped Runtime Context
  ↓
Agent Runtime
  ↓
Generate Text
  ├── Resolve Avatar reference → AvatarState/Renderer
  └── Resolve Voice reference
          ↓
      Voice Server
          ↓
      Voice Profile / Provider
          ↓
      Audio
```

Backend 决定使用哪个能力引用；能力服务决定如何执行该能力。

## 9. Migration Strategy — Future

### Phase 1: Keep current Backend Identity

- 保持 `CompanionProfile` 为 Canonical Identity 真源。
- 保持 `settings.voice_id` 与 `settings.avatar_id` 现有选择方式。
- 保持 Voice Server Character/Voice API 兼容。
- 不把 Voice Server PersonaBuilder 接入 Backend LLM。
- 明确记录相同字符串 ID 不代表同一命名空间。

### Phase 2: Add voice_reference and avatar_reference

- 在 Backend Identity Domain 中定义版本化引用值对象。
- 将 `voice_id` 和 `avatar_id` 从独立 Settings 选择迁移为 Identity reference。
- 为现有默认 Profile 填充明确的 `default` 引用。
- 定义引用验证和缺失能力的 fail-open/fail-closed 策略。
- 保持 Voice/Avatar Profile 仍在各自 Repository/服务中，不复制进 Identity。

### Phase 3: Reduce Voice Server Character to Voice Profile compatibility

- Backend 成为名称、Personality 和 Behavior 的唯一来源。
- Voice Server Character 中的 `name`、persona 和 speaking style 不再作为生产身份输入。
- Character API 可暂时保留为兼容/实验 API。
- Voice Server 的长期稳定接口围绕 Voice Profile、preview、ASR 和 TTS。
- PersonaBuilder 不再承担生产 LLM Identity Prompt 所有权。

这里的“降级”指职责收敛，不要求删除现有目录或破坏 API。

### Phase 4: Unified Companion Identity Runtime

- Client/API 显式选择 `companion_id`。
- Backend 一次解析 Profile、Personality、Voice Reference 和 Avatar Reference。
- Agent、Voice 和 Avatar 消费同一个请求级 Identity snapshot。
- Desktop、未来 Hardware Renderer 使用统一 Avatar/Voice capability reference。
- 增加 Schema migration 和兼容版本处理。

以上迁移均为 **Future**，本文不修改现有数据库或 API。

## 10. Design Rules

### 10.1 Single source of truth

- Backend `CompanionIdentity` 是身份唯一真源。
- 不允许 Backend Profile 与 Voice Server Character 同时向 Agent 注入人格。
- 旧 `PersonalityProfile` 只能通过 Adapter 进入 Canonical model。

### 10.2 Reference, do not copy

- Identity 只保存 `voice_id`、provider hint 和 `avatar_id`。
- Identity 不复制 VoiceProfile 或 AvatarProfile。
- Identity 不保存模型路径、音频资源或 Renderer asset details。

### 10.3 Namespace isolation

- `companion_id` 属于 Backend Identity 命名空间。
- `voice_id` 属于 Voice Capability 命名空间。
- `avatar_id` 属于 Avatar Domain 命名空间。
- 三者不得通过字符串相等推断关联。

### 10.4 Static versus runtime state

- Personality 和 Behavior Rules 属于稳定 Identity。
- Memory、Relationship、Emotion、Conversation 和 Task 状态属于 Runtime Context。
- AvatarState 是运行状态，不属于 Identity document。
- VoiceStyle 可以按请求派生，不应固化为完整音频参数快照。

### 10.5 Service boundaries

明确禁止：

- Voice Server 保存或管理完整 Personality。
- Voice Server 生成生产 Agent Identity Prompt。
- TTS 服务管理 Memory、Relationship 或 Emotion。
- Avatar 服务管理 Canonical Identity。
- Renderer 直接修改 Identity 持久化。
- Agent 直接访问 Voice/Avatar 资源文件。

### 10.6 Capability failure isolation

Future Runtime 应保留当前 fail-open 原则：

- Voice reference 无法解析时，不应丢失文本回复。
- Avatar reference 无法解析时，不应阻断 Chat。
- Voice/Avatar 能力失败不应回滚已成功的 Memory、Relationship、Emotion 或 Conversation 状态。

### 10.7 Versioning

- Identity 文档必须携带 `schema_version`。
- Schema migration 由 Backend 管理。
- Voice Server 和 Avatar Domain 不应自行升级 Canonical Identity Schema。
- Capability API 可以独立版本化，但必须保持引用 ID 的明确语义。

## 11. Validation Against Current Code

| v0.1 概念 | 当前是否存在 | 说明 |
| --- | --- | --- |
| Canonical `CompanionProfile` | Current | Backend 已实现并由 SQLite 持久化 |
| Personality Provider/Context | Current | 已进入 ConversationOrchestrator |
| `behavior_rules` | Current | 已是 CompanionProfile 字段 |
| Backend VoiceProfile/VoiceStyle | Current | 已有 Repository、Provider、Policy 和 ChatResponse Context |
| Voice Server Voice Profile | Current | 目录 JSON + VoiceManager |
| AvatarProfile/AvatarState | Current | Backend Repository、Provider、Service、Candidate 机制已存在 |
| Desktop Avatar Renderer | Current | Vue Renderer 与 Runtime Store 已存在 |
| `CompanionIdentity` Schema class | Future | 当前不存在 |
| `voice_reference` in CompanionProfile | Future | 当前由 settings.voice_id 独立选择 |
| `avatar_reference` in CompanionProfile | Future | 当前由 settings.avatar_id 独立选择 |
| Identity API | Future | 当前 Backend 没有 Identity CRUD/resolve API |
| Identity-aware Hardware Renderer | Future | `hardware/` 当前无实现 |
| Voice Server pure capability migration | Future | 当前仍保留 Character/Persona API |

## 12. Final Recommendation

Identity Reference Schema v0.1 应作为 Backend Identity Domain 的未来契约，而不是跨服务复制数据的格式。

建议后续实现优先级：

1. 在 Backend 定义不可变 `VoiceReference` 和 `AvatarReference` 值对象。
2. 扩展 Canonical Identity persistence，使引用与 `companion_id` 一起保存。
3. 让 Runtime 从一个 Identity snapshot 解析 Voice/Avatar，而不是分别读取默认 Settings。
4. 保持 Voice Server Voice Profile 和 Avatar Profile 在各自能力域内。
5. 最后再迁移 Voice Server Character 的身份字段，避免提前破坏现有 API。

在这些步骤实施前，当前代码仍维持现状；本文所有 Schema 和迁移内容均为 **Future**。
