# Companion Identity Architecture Analysis

> 本文档基于 2026-08-05 当前工作区中的源码、目录和 JSON 配置。文中的 **Current** 表示已有代码；**Planned / Future** 表示架构建议，不代表已经实现。

## Executive Summary

当前项目存在两个与“身份/角色”有关、但彼此独立的系统：

- Backend 的 `CompanionProfile` 是 Agent Runtime 当前唯一稳定人格真源。它被 SQLite 持久化，经 `PersonalityProvider` 和 `PersonalityContextBuilder` 进入 Agent Context。
- Voice Server 的 Character 是目录驱动的本地角色配置，负责名称、简化人格描述、说话方式和 `voice_id` 绑定。它只用于 Character API、Persona Prompt 查询和 Voice 选择，没有进入 Backend Chat Runtime。

二者目前没有共同 ID、共享 Schema 或同步协议。Voice Server 的 `character_id` 不等于 Backend 的 `companion_id`，即便它们都使用 `default` 之类的字符串，也没有代码建立语义等价关系。

未来推荐采用方案 A：由 Backend 管理 Canonical Identity，Voice Server 收敛为语音能力提供者。

## 1. Current Identity Related Components

### 1.1 Backend Personality System — Current

#### 所在目录

```text
backend/app/
├── core/companion/
│   ├── models.py                 # CompanionProfile
│   └── personality.py            # PersonalityTraits / SpeakingStyle
├── modules/companion/
│   ├── service.py                # CompanionService
│   ├── store.py                  # CompanionStore Protocol
│   └── sqlite_store.py           # SQLiteCompanionStore
├── modules/personality/
│   ├── profile.py                # 旧 PersonalityProfile
│   ├── adapter.py                # LegacyPersonalityAdapter
│   ├── provider.py               # PersonalityProvider
│   ├── context.py                # PersonalityContext / Builder
│   ├── loader.py                 # 旧 JSON loader
│   └── service.py                # 旧内存 Service
├── core/config/personality.json  # 旧兼容配置
└── core/orchestrator/
    └── orchestrator.py           # Runtime 上下文编排
```

#### Canonical model：CompanionProfile

`backend/app/core/companion/models.py` 定义了不可变 `CompanionProfile`：

| 字段 | 类型/含义 |
| --- | --- |
| `companion_id` | Companion 的唯一标识，默认 UUID |
| `name` | Companion 名称 |
| `identity` | 身份描述，默认“温暖可靠的 AI 伙伴” |
| `personality` | 兼容性人格描述字符串 |
| `traits` | `PersonalityTraits` 数值特征 |
| `speaking_style` | 兼容性说话风格字符串 |
| `style` | 结构化 `SpeakingStyle` |
| `behavior_rules` | 不可变行为规则集合 |
| `preferences` | Companion 自身偏好集合 |
| `created_at` / `updated_at` | UTC 时间戳 |

`PersonalityTraits` 当前字段为 `warmth`、`humor`、`curiosity`、`patience` 和 `formality`，取值均为 `0.0–1.0`。

`SpeakingStyle` 当前字段为：

- `tone`
- `response_length`：`short | medium | long`
- `emoji_usage`：`none | low | medium | high`
- `formality`：`0.0–1.0`

`SQLiteCompanionStore` 把 Profile 保存在 `companion_profiles` 表中。默认配置路径为 `backend/data/companion.db`。

#### Runtime 读取方式

```text
SQLiteCompanionStore
  ↓
CompanionService
  ↓
PersonalityProvider.get_personality(user_id)
  ↓
CompanionProfile
  ↓
PersonalityContextBuilder.build(profile)
  ↓
PersonalityContext
  ↓
ConversationOrchestrator / AgentContext formatter
  ↓
LLM context
```

`PersonalityProvider` 接收 `user_id`，但当前会丢弃该参数并读取默认 Companion Profile。因此当前人格是 Companion 级别，而不是按用户分别保存。

`PersonalityContextBuilder` 不直接生成完整最终 Prompt；它把 Profile 转为结构化 `PersonalityContext`，随后由 Backend 的 Agent Context formatter 参与上下文格式化。

#### 旧 PersonalityProfile 的状态

`backend/app/modules/personality/profile.py` 中仍有可变 `PersonalityProfile(name, style, traits)`。它不是 Runtime 的独立人格真源：

- `LegacyPersonalityAdapter` 可在旧 `PersonalityProfile` 与 `CompanionProfile` 之间转换。
- Runtime 初始化时可以从旧 `personality.json` 加载数据，用于创建初始 `CompanionProfile`。
- 一旦进入当前 Runtime，`PersonalityProvider` 返回的是 `CompanionProfile`。

因此，旧 `PersonalityProfile` 当前属于兼容入口，而不是第二个 Canonical Identity。

#### API 边界

Backend 没有独立的 Personality CRUD HTTP API。人格通过内部 Runtime 注入 `POST /chat`；Chat API 请求中没有 `companion_id` 或 Character 字段。

### 1.2 Voice Server Character System — Current

#### 所在目录

```text
voice-server/
├── characters/
│   ├── default/config.json
│   └── momo/config.json
├── managers/
│   ├── character_manager.py
│   └── voice_manager.py
├── services/
│   └── persona_builder.py
├── voices/
│   ├── default/
│   └── test_voice/
└── api/
    ├── characters.py
    └── tts.py
```

#### Character 配置模型

Character 没有 Python dataclass 或数据库表；其真实模型是目录中的 JSON：

```json
{
  "id": "momo",
  "name": "Momo",
  "description": "可爱的AI陪伴伙伴",
  "voice_id": "test_voice",
  "persona": {
    "traits": [
      "活泼",
      "喜欢鼓励用户",
      "温暖"
    ]
  },
  "speaking_style": {
    "tone": "friendly",
    "sentence_length": "short"
  }
}
```

当前角色：

- `default`：名称 `Companion`，引用声音 `default`。
- `momo`：名称 `Momo`，引用声音 `test_voice`。

#### CharacterManager

`CharacterManager` 负责：

- 从 `characters/{character_id}/config.json` 读取角色。
- 校验路径安全、必填字段及目录名与配置 ID 一致。
- 校验 `persona.traits` 是非空字符串列表。
- 校验 `speaking_style.tone` 和 `sentence_length`。
- 通过 `VoiceManager.get_voice()` 只读验证 `voice_id` 存在。
- 提供完整读取和摘要列表。

它不负责数据库、LLM、Prompt、TTS 推理或 Backend 同步。

#### PersonaBuilder

`PersonaBuilder` 是纯转换器：

```text
Character dict
  ↓
name + traits + tone + sentence_length
  ↓
确定性中文 system_prompt
```

它固定使用 LF，无文件访问，不调用 CharacterManager、LLM、Memory 或 Agent。当前只有 `GET /characters/{character_id}/prompt` 使用它。

#### Voice Profile 关系

Character 通过 `voice_id` 引用 `voices/{voice_id}/config.json`。Voice Profile 当前字段为：

- `id`
- `name`
- `description`
- `prompt_audio`
- `prompt_text`

`VoiceManager` 解析安全的本地 prompt WAV 路径。`CosyVoiceProvider.generate(text, voice_id=...)` 使用 Voice Profile 的参考音频与参考文本执行 CosyVoice2 zero-shot 推理。

Character 与声音之间只有配置引用；当前没有一个 API 自动接收 `character_id` 并完成 TTS。客户端需要先读取 Character，再用其 `voice_id` 调用带 `voice_id` 的 `/tts`。

#### 当前 API

- `GET /characters`
- `GET /characters/{character_id}`
- `GET /characters/{character_id}/prompt`
- `GET /voices`
- `GET /voices/{voice_id}/preview`
- `POST /tts`（可选 `voice_id`）

Voice Server 当前没有 Chat/LLM API；Persona Prompt 没有被发送到真实 LLM。

## 2. Current Data Model Comparison

下表中的“建议归属”属于 **Planned / Future** 架构建议；“Backend/Voice Server”列描述当前代码。

| 能力 | Backend（Current） | Voice Server（Current） | 是否重复 | 建议归属（Future） |
| --- | --- | --- | --- | --- |
| Identity ID | `CompanionProfile.companion_id`，UUID/字符串，SQLite 持久化 | `Character.id`，等于目录名 | 概念重复，标识不互通 | Backend Canonical Identity；外部能力通过引用 ID 关联 |
| Name | `CompanionProfile.name` | `Character.name` | 是 | Backend Profile |
| Identity description | `CompanionProfile.identity` 与兼容字段 `personality` | `Character.description` | 部分重复，语义不完全相同 | Backend Profile / Personality |
| Personality traits | 结构化数值 `PersonalityTraits`，另有兼容描述 | `persona.traits` 字符串列表 | 是，结构不同 | Backend Personality |
| Speaking style | `SpeakingStyle(tone, response_length, emoji_usage, formality)` | `tone + sentence_length` | 是，字段名/能力不同 | Backend Personality；向 Voice 传递派生后的 VoiceStyle |
| Behavior rules | `CompanionProfile.behavior_rules` | 没有独立字段；traits 可能被用作描述 | 否 | Backend Identity |
| Companion preferences | `CompanionProfile.preferences` | 无 | 否 | Backend Identity |
| Voice ID/reference | Backend `VoiceProfile.voice_id`、SQLite VoiceRepository、Voice Context | Character `voice_id` + VoiceManager Voice Profile | 是，当前 ID 空间未声明一致 | Backend Identity 保存 voice reference；Voice Server 提供 voice capability/catalog |
| Voice acoustic profile | Backend `VoiceProfile` 描述 provider/language/speaker/style config | prompt WAV、prompt text、preview、zero-shot Provider | 部分重叠 | Backend 持有逻辑引用；Voice Server 持有模型/音频资源与解析 |
| Emotion | 按 `user_id` 的持久化 Companion `EmotionState`，请求级 Candidate | Character 无 emotion | 否 | User-scoped Runtime Context |
| Memory | 独立 Memory Entity、Service、SQLite Repository、检索/智能策略 | 无 | 否 | User-scoped Runtime Context；不嵌入静态 Identity |
| Relationship | 按 `user_id` 的 `RelationshipState` 与 SQLite Repository | 无 | 否 | User-scoped Runtime Context |
| Avatar | `AvatarProfile` 可选关联 `companion_id`；`AvatarState` 按 `avatar_id` | Character 无 Avatar 字段 | 否 | Identity 保存 avatar reference；Avatar 状态保持独立 Runtime |
| Persona prompt | Backend 从结构化 Personality/Relationship/Emotion 等 Context 格式化 LLM 上下文 | `PersonaBuilder` 直接生成固定 system prompt | 目标相似，实现重复 | Backend Agent Context Builder；Voice Server 不生成 LLM Prompt |
| Persistence | 多个 SQLite Repository | Character/Voice JSON 目录与 WAV 文件 | 不同机制 | Backend 持有 Identity 状态；Voice Server 持有能力资产 |

## 3. Current Runtime Flow

### 3.1 Backend Chat Flow — Current

```text
User Input
  ↓
POST /chat
  ↓
ChatService
  ├── 保存 User Message
  ├── Memory extraction/persistence
  ├── 加载 CompanionProfile
  └── 创建请求级 Emotion / Avatar / Voice contexts
  ↓
AgentController
  ↓
ConversationOrchestrator
  ├── Conversation History
  ├── Memory Retrieval
  ├── PersonalityProvider → CompanionProfile
  ├── PersonalityContextBuilder
  ├── RelationshipProvider
  ├── EmotionProvider + Candidate Emotion
  ├── AvatarProvider + Candidate Avatar
  ├── VoiceProfileProvider + VoiceStylePolicy
  ├── Planning / Tools / Tasks
  └── LLMProvider
  ↓
Assistant Reply
  ↓
保存 Assistant Message
  ↓
提交 Relationship / Emotion / Avatar 状态（失败时 fail-open）
  ↓
reply + avatar_state + optional voice_context
```

Backend Runtime 不读取 `voice-server/characters/`，也不调用 Character API 或 Persona Prompt API。

### 3.2 Voice Flow — Current

#### Backend 驱动的 Desktop 标准语音输出

```text
Backend ChatResponse.voice_context
  ↓
Desktop voice:synthesize IPC
  ↓
Voice Server POST /tts
  ↓
TTSRuntime
  ↓
MockTTSProvider or CosyVoice SFT Provider
  ↓
audio/wav
  ↓
Desktop AudioPlayer
```

这是 Backend 和 Voice Server 当前唯一直接涉及“身份表达”的连接点：Backend 可以提供 `voice_context.profile` 和 `voice_context.style`，Desktop 把它们透传给 Voice Server `/tts`。

但是，这条链路并不使用 Voice Server Character，也不传 `character_id`。Desktop 的 `VoiceServerClient` 当前只发送 `voice_profile` 和 `voice_style`。

#### Voice Server Character/zero-shot 路径

```text
GET /characters/{character_id}
  ↓
调用方读取 voice_id
  ↓
POST /tts { text, voice_id }
  ↓
VoiceManager.get_voice(voice_id)
  ↓
prompt.wav + prompt_text
  ↓
CosyVoice2 inference_zero_shot
  ↓
output/{voice_id}/{uuid}.wav
```

这条路径当前没有被 Desktop Chat Flow 使用。

#### Persona Prompt 路径

```text
GET /characters/{character_id}/prompt
  ↓
CharacterManager
  ↓
PersonaBuilder
  ↓
JSON system_prompt
```

Prompt 返回后没有后续 LLM 调用。

### 3.3 当前连接点总结

| 连接 | 当前是否存在 |
| --- | --- |
| Backend `voice_context` → Desktop → Voice Server `/tts` | 是 |
| Backend `companion_id` → Voice Server `character_id` | 否 |
| Backend Personality → Voice Server Character | 否 |
| Voice Server Persona Prompt → Backend LLM | 否 |
| Voice Server Character `voice_id` → Desktop Chat voice output | 否 |
| Backend VoiceProfile → Voice Server standard `/tts` request | 是，通过可选 `voice_profile` |

## 4. Current Architecture Gap and Risks

### 4.1 两套人格描述

Backend `CompanionProfile` 与 Voice Server Character 都保存名称、traits 和 speaking style。两者不是同一个模型，也没有转换器。修改其中一处不会更新另一处。

### 4.2 ID 没有映射

当前不存在：

- `companion_id ↔ character_id` 映射表。
- ID 命名空间约定。
- API 请求中的映射字段。
- 共享 ID 校验。

因此 `character_id="default"` 不能被视为等于某个 Backend `companion_id`。Backend 默认 `companion_id` 通常由 Profile UUID 或数据库中的默认记录确定；Voice Server 的 ID 是目录名。

### 4.3 没有同步协议

当前不存在 Profile 变更事件、版本号对账、拉取/推送协议或冲突解决策略。Backend SQLite 和 Voice Server JSON 可以长期产生不同的名称、人格特征和表达风格。

### 4.4 没有共享 Schema

相近字段具有不同结构：

- Backend traits 是五个数值维度；Character traits 是自由文本列表。
- Backend 使用 `response_length`；Character 使用 `sentence_length`。
- Backend SpeakingStyle 还包含 emoji usage 和 formality。
- Voice Server Character 直接包含 `voice_id`；Backend Voice Profile 位于独立 Voice Domain/Repository。

直接合并 JSON 会丢失语义或需要未经定义的转换规则。

### 4.5 Prompt 构造重复

Backend 已从多个结构化 Context 构建 Agent/LLM 上下文；Voice Server 又通过 PersonaBuilder 生成独立 System Prompt。若未来两条路径同时进入 LLM，可能产生冲突身份指令。

### 4.6 Voice reference 语义未统一

Backend 的 `VoiceProfile` 面向 Provider、language、speaker 和 VoiceStyle；Voice Server 目录 Profile 面向 zero-shot prompt 资产。二者都使用 `voice_id`，但没有代码证明两个 ID 空间一致。

### 4.7 服务职责扩张风险

如果继续在 Voice Server Character 中增加 Memory、Relationship、Emotion、行为状态或 LLM 逻辑，Voice Server 将从语音能力服务演变成第二个 Companion Core。这会重复 Backend 已实现的生命周期和持久化边界。

## 5. Proposed Identity Architecture — Planned / Future

### 5.1 Recommended ownership

采用方案 A：Backend 管理 Canonical Identity。

```text
Backend: Canonical Companion Identity

Companion Identity
├── Profile
│   ├── companion_id
│   ├── name
│   └── identity description
├── Personality
│   ├── traits
│   └── speaking style
├── Voice reference
│   └── voice_id / voice capability reference
├── Avatar reference
│   └── avatar_id
└── Behavior rules

User-scoped Runtime Context
├── Memory
├── Relationship
└── Companion Emotion toward user
```

#### Identity 是静态/稳定定义

Identity 描述 Companion 是谁以及默认如何表达：

- 名称和身份描述。
- 稳定人格参数。
- 默认行为规则。
- Voice capability 引用。
- Avatar capability 引用。

它应由 Backend 统一持久化和版本化，并通过 Agent Runtime 消费。

#### Runtime Context 是动态状态

Memory、Relationship 和 Companion Emotion 与具体用户及交互历史有关：

- Memory 保存用户事实、偏好和经历。
- Relationship 保存熟悉度、信任、互动次数等长期关系状态。
- Companion Emotion 保存 Companion 面向某个用户的当前情绪状态。

这些状态可以共同影响当前 Agent Context，但不应被复制进静态 Identity Profile。现有独立 Repository 和事务边界应保留。

#### Voice Server 的未来职责

Voice Server 只负责 Voice Capability：

- 枚举可用声音。
- 校验 `voice_id`。
- 管理模型、speaker、prompt audio 和 preview 资产。
- 接收 Backend 已计算完成的 Voice Profile/Voice Style。
- 文本到音频的推理。

Voice Server 不应拥有 Companion Personality、Memory、Relationship、Emotion、Agent 或最终 Prompt。

### 5.2 Identity resolution flow — Planned / Future

```text
Client selects companion_id
  ↓
Backend IdentityService
  ↓
Canonical CompanionProfile
  ├── PersonalityContext
  ├── voice_id reference
  └── avatar_id reference
  ↓
Agent Runtime combines user-scoped contexts
  ↓
Assistant reply + resolved VoiceContext
  ↓
Voice Server receives voice capability request
  ↓
Audio
```

Voice Server 不需要知道完整 `companion_id`，除非未来仅作为审计/路由元数据；声音解析应以明确的 Voice Capability ID 为边界。

## 6. Architecture Options

### Option A: Backend Canonical Identity — Recommended / Future

Backend 持有唯一 Identity Schema 和状态，Voice Server 只维护可引用的声音资产及推理能力。

优点：

- 符合当前 Agent Runtime、SQLite CompanionStore 和 Context Builder 边界。
- 避免多个 System Prompt 或人格真源。
- Memory、Relationship、Emotion 能继续保持独立且按用户管理。
- Voice Server 可替换、重启或部署到其他设备而不改变 Companion 身份。

### Option B: Shared Identity Schema — Not selected / Future alternative

Backend 与 Voice Server 共享 Schema，并各自保存一部分 Identity 副本。

主要风险：

- Schema 版本必须同步升级。
- 两个进程可能持有不同版本或不同数据。
- 需要事件、缓存失效、冲突解决和迁移协议。
- Voice Server 会被迫理解不属于语音推理的字段。

### Option C: Voice Server Character as Canonical Identity — Not recommended

把 `characters/{id}/config.json` 作为身份真源。

不推荐原因：

- 违反现有服务边界：Voice Server 当前职责是 ASR/TTS 和本地语音资产。
- Backend Agent、Memory、Relationship、Emotion 和 Avatar 已围绕自己的领域模型运行。
- 目录 JSON 缺少 Backend Profile 的结构化 traits、行为规则、时间戳和持久化服务接口。
- 会让 Agent Runtime 依赖 Voice Server 的可用性。

## 7. Migration Strategy — Planned / Future

### Phase 1: Keep current architecture

- 保持 Backend `CompanionProfile` 为 Runtime 真源。
- 保持 Voice Server Character API 可用于实验和 Voice Profile 浏览。
- 不把 Voice Server Persona Prompt 接入 Backend LLM。
- 不假设相同字符串 ID 表示同一实体。
- 记录当前字段差异和使用方。

### Phase 2: Define a unified Identity Schema

- 在 Backend 定义 Canonical Identity Schema 及版本。
- 明确 `companion_id`、`voice_id`、`avatar_id` 是不同类型的引用。
- 定义 Backend SpeakingStyle 到 VoiceStyle 的派生规则。
- 定义现有 Character JSON 到 Identity import DTO 的一次性映射；import DTO 不成为第二真源。
- 明确 User-scoped Runtime Context 不嵌入 Identity。

### Phase 3: Backend manages Identity

- Backend 提供 IdentityService/Repository 边界和必要的只读查询能力。
- Client 选择 `companion_id`，Backend 解析 Personality、Voice 和 Avatar 引用。
- Agent Context 只从 Backend Canonical Identity 构造。
- 将 Voice Server Character 配置中的身份字段迁移或转为兼容展示数据。

### Phase 4: Voice Server becomes Voice Capability provider

- Voice Server 接收明确的 `voice_id`、Voice Profile 和 VoiceStyle。
- Voice Server 仅维护声音 catalog、模型资源、preview 和推理。
- 移除 Voice Server 对最终 LLM Persona Prompt 的所有权。
- Character endpoints 若继续保留，应标记为兼容 API 或由 Backend Identity API 替代。

以上阶段均为 **Planned / Future**，当前代码没有执行这些迁移。

## 8. Development Recommendation

### 当前优先事项

1. 把 `CompanionProfile`、Backend VoiceProfile 和 AvatarProfile 之间的引用关系写成明确 Schema，而不是继续依赖多个 `default` 字符串。
2. 明确 Identity Context 与 User-scoped Runtime Context 的组合边界。
3. 保持 Backend Agent Runtime 是 Personality/Behavior/Prompt 决策位置。
4. 让 Voice Server 的演进集中在 Voice Capability、模型生命周期、声音资产和稳定音频契约。

### 暂时不要继续扩展

当前不建议继续给 Voice Server Character 增加：

- Memory。
- Relationship。
- Emotion 状态。
- Agent 或 LLM 调用。
- 更复杂的行为规则。
- 第二套长期人格存储。

这些能力已经属于 Backend，继续扩展会扩大双真源问题。

### 下一阶段建议

下一阶段应围绕 Backend Agent Runtime 继续加强现有能力的组合与边界：

- Memory：检索质量、生命周期和 Context 预算。
- Context：Identity、用户状态和任务上下文的结构化组合。
- Tool：权限、执行结果和错误隔离。
- Planning：计划与任务执行的稳定集成。
- Hardware Interface：定义只消费 Backend 决策与 Avatar/Voice Runtime 的适配边界；实际硬件实现仍为 **Planned / Future**。

Identity 统一之前，Voice Server Character 最适合作为实验性目录配置和声音选择入口，而不是继续演化为 Companion Core。

## 9. Final Recommendation

当前架构的主要问题不是缺少更多人格字段，而是相同概念已经分散在两个没有映射关系的系统中。

最终建议：

- 认可 Backend `CompanionProfile` 为唯一 Canonical Identity。
- 保留旧 `PersonalityProfile` 作为 Adapter，不恢复为独立来源。
- 将 Voice Server Character 明确视为当前本地 Character/Voice 目录能力，而不是身份真源。
- 在迁移前不让 Voice Server Persona Prompt 进入生产 LLM 流程。
- 未来由 Backend 解析 `companion_id → voice_id/avatar_id`，Voice Server 只执行语音能力。
- Memory、Relationship 和 Companion Emotion 保持 User-scoped Runtime Context，不并入静态 Identity。

这一方向与当前代码中 Backend 的 Agent/Context/Repository 架构一致，也能避免 Voice Server 成为第二个状态中心。
