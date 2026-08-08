# Companion Architecture Constitution

## Status and Authority

本文档是 Companion 项目的最高架构约束。

所有新增功能、重构、迁移、API、数据模型、Provider、Repository、Runtime、Desktop、Voice Server、Avatar 和未来 Hardware 实现都必须遵守本文档。若较早的设计文档、计划或代码注释与本文档冲突，以本文档为准；若当前代码与本文档不一致，应将其记录为兼容债务并通过测试保护的渐进迁移修正，而不是再创建一套平行实现。

本文使用以下规范词：

- **MUST / 必须**：不可违反的架构要求；
- **MUST NOT / 禁止**：不可引入的依赖或所有权；
- **SHOULD / 应当**：默认选择，偏离时必须记录理由；
- **MAY / 可以**：在不违反其他规则时允许的实现选择。

## 1. Single Source of Truth

### 1.1 Constitution Rule

每个核心 Domain 必须只有一个 Canonical Source。Runtime Context、DTO、Adapter、缓存、索引、Prompt 表示和外部引用均为派生视图，不得成为第二数据源。

| Domain | Single Source of Truth | Canonical meaning |
| --- | --- | --- |
| Identity | Backend `CompanionProfile` | Companion 是谁 |
| Personality | `CompanionProfile` 中的人格字段 | Companion 如何稳定表达与行动 |
| Memory | Backend `app.memory` | 用户过去发生了什么以及哪些信息值得长期保留 |
| Relationship | Backend Relationship Domain / `RelationshipState` | Companion 与用户的长期关系如何变化 |
| Emotion | Backend `app.modules.emotion.EmotionState` | Companion 面向某个用户的当前长期情绪状态 |
| Voice | Voice Server VoiceProfile / `voice_id` | 声音资产、prompt、speaker 与语音生成能力 |
| Avatar | Backend Avatar Domain / `AvatarState` | Avatar 当前表现状态及其运行时生命周期 |
| Conversation | Backend Conversation Domain | 当前会话和持久化消息历史 |

### 1.2 Identity

`CompanionProfile` 是唯一 Canonical Identity。

- `ResolvedIdentity` 是运行时聚合视图，不是新数据源；
- `PersonalityContext` 是由 `CompanionProfile` 构造的只读 Context；
- 旧 `PersonalityProfile` 只能作为兼容 Adapter 输入；
- `VoiceReference` 和 `AvatarReference` 是能力引用，不复制外部 Profile；
- Voice Server Character 不等于 Backend Identity，也不得升级为 Canonical Identity。

### 1.3 Memory

`app.memory` 是唯一生产 Memory Domain。

- `app.core.memory` 与 `app.modules.memory` 中的旧模型和提取器只可作为兼容层；
- 新的 Memory Policy、Retrieval、Lifecycle 或 Intelligence 能力必须扩展 `app.memory`；
- 不得创建第二套 Memory Entity、Repository、SQLite 表或召回系统；
- Relationship 数值状态、Companion Emotion 状态和 Companion Identity 不得作为普通 Memory 保存。

### 1.4 Relationship

Relationship Domain 是 familiarity、trust、affection、interaction count 和 last interaction time 的唯一所有者。

- Relationship Memory 可以记录关系事件，但不得替代 `RelationshipState`；
- 其他 Domain 不得直接修改关系数值；
- 更新必须通过 Relationship Service 和 Repository 边界完成。

### 1.5 Emotion

`app.modules.emotion.EmotionState` 是 Companion 面向某个用户的长期 Emotion 唯一来源。

- `app.core.emotion.EmotionState` 属于用户情绪检测职责，必须保持分离；
- Emotion Candidate 仅存在于请求生命周期，不是第二持久化来源；
- Candidate 只有在所属事务成功边界后才可提交；
- Proactive、Avatar、Voice 和 Agent 只能读取或消费 Emotion Context，不得直接修改持久化 Emotion。

### 1.6 Voice

Voice Server VoiceProfile 是声音能力资源的唯一来源。

- Voice Server 持有 `voice_id`、prompt audio、prompt text、speaker、preview 和模型能力；
- Backend 只持有 `VoiceReference`、VoiceStyle 和请求级 VoiceContext；
- Backend 不复制音频资源或模型路径；
- Voice Server 不拥有 Identity、Personality、Memory、Relationship、Emotion 或 Agent Runtime。

### 1.7 Avatar

Avatar Domain 是 Avatar Profile 和 Avatar State 的所有者；统一 `AvatarState` 是当前表现状态的唯一模型。

- AvatarState 按 `avatar_id` 隔离，不绑定 `user_id`；
- Renderer、Agent、Emotion 和 Hardware Adapter 不得创建平行 AvatarState；
- Renderer 只能消费状态并报告受控事件，不得直接修改持久化状态；
- Avatar Candidate 必须服从请求事务边界。

### 1.8 Duplicate Domain Prohibition

禁止：

- 创建第二套 Identity、Personality、Memory、Relationship、Emotion、Voice Profile、Avatar State 或 Context 系统；
- 通过更换目录名、DTO 名或 Service 名规避 Single Source of Truth；
- 将缓存、索引、Prompt、外部 JSON 或 Renderer State 当作 Canonical Domain；
- 让多个服务分别保存并独立修改同一个 Domain 的权威副本；
- 在没有明确迁移和删除旧路径的计划时长期并行两套实现。

## 2. Domain Ownership

### 2.1 Identity Domain

**负责：**

- CompanionProfile；
- Companion 名称、身份描述和稳定人格；
- Personality Traits、Speaking Style、Preferences 和 Behavior Rules；
- VoiceReference 与 AvatarReference；
- companion_id 解析和 `ResolvedIdentity`。

**不负责：**

- 用户 Memory；
- Relationship 或 Emotion 状态；
- Voice/Avatar 资源加载；
- Prompt 拼接；
- LLM 调用；
- Desktop 或 Hardware 渲染。

### 2.2 Memory Domain

**负责：**

- Memory Entity 与 MemoryType；
- Memory Candidate、Policy、Decision 和 Importance；
- Memory 持久化、检索和排名；
- 去重、冲突、老化和容量治理的未来生命周期能力；
- 向 Runtime 提供相关 Memory 的 Provider 边界。

**不负责：**

- 定义 Companion Identity；
- 保存 Relationship 数值状态；
- 保存当前 Companion Emotion；
- 构造 AgentContext；
- 拼接 Prompt；
- 调用 LLM；
- 决定 Desktop/Voice/Avatar 表现。

### 2.3 Relationship Domain

**负责：**

- 按 user_id 隔离的 RelationshipState；
- familiarity、trust、affection 和 interaction_count；
- 互动影响规则；
- Relationship Provider、Service 和 Repository；
- 在明确成功边界后持久化关系变化。

**不负责：**

- 保存一般用户事实；
- 定义 Companion Personality；
- 推断或持久化 Emotion；
- 生成 Prompt 或消息；
- 主动调度与投递。

### 2.4 Emotion Domain

**负责：**

- 按 user_id 隔离的 Companion EmotionState；
- Emotion Policy 与 Candidate；
- Emotion Context 转换；
- Candidate 的请求级生命周期和成功后提交；
- 向 Avatar、Voice、Agent 和 Proactive 提供只读状态。

**不负责：**

- 用户长期 Memory；
- Relationship 更新；
- AvatarState 或 VoiceStyle 持久化；
- Prompt 拼接；
- LLM 调用；
- 主动消息投递。

### 2.5 Context Domain

**负责：**

- 通过 Builder / Assembler 聚合已有 Domain 的只读状态；
- 创建请求级、不持久化的 Runtime Context；
- 将 Provider 输出转换为 Agent、Proactive、Voice 或 Avatar 可消费的结构；
- 保持不同 Context 的职责和生命周期明确。

**不负责：**

- 创建新的持久化真源；
- 直接访问具体 Repository 或数据库；
- 修改 Domain State；
- 决策 Memory 是否保存；
- 拼接最终 Prompt；
- 调用 LLM 或 Delivery。

### 2.6 Proactive Domain

**负责：**

- 将只读状态转换为 TriggerSignal；
- 通过 ProactivePolicy 做确定性发送决策；
- 聚合 ProactiveContext；
- 将 Context 交给同步或异步 Message Generator；
- 通过 `ProactiveMessageDeliveryPort` 隔离投递实现；
- 未来的频率、静默和幂等策略。

**不负责：**

- Memory、Relationship 或 Emotion 的持久化；
- 修改 Identity；
- 直接读取 Repository；
- 调用 ChatService 模拟用户输入；
- 拼接通用 Agent Prompt；
- 实现 Desktop、Push 或 Hardware 传输；
- 自主 LLM 循环；
- 在没有授权和频率控制时自动运行。

### 2.7 Voice Domain

**负责：**

- Voice Server 的 ASR/TTS 能力；
- VoiceProfile、voice_id、声音资产和 Provider；
- FunASR/CosyVoice 模型适配；
- 音频输入输出契约、preview 和诊断；
- Backend 的 VoiceReference、VoiceStyle 与 VoiceContext 计算边界。

**不负责：**

- Canonical Identity 或 Personality；
- Memory、Relationship、Emotion；
- Agent、Chat 或 Prompt；
- Desktop UI；
- Avatar 状态。

Backend Voice Domain 与 Voice Server Capability 可以通过轻量引用协作，但不得形成两个 Voice Profile 真源。

### 2.8 Avatar Domain

**负责：**

- AvatarProfile 和统一 AvatarState；
- expression、action、visibility 和生命周期；
- Expression Policy 与请求级 Candidate；
- Renderer 可消费的状态快照；
- 未来 Desktop/Hardware Renderer Adapter 边界。

**不负责：**

- Identity、Memory、Relationship 或 Emotion 的所有权；
- LLM 和 Prompt；
- Voice 合成；
- Agent 决策；
- Renderer 内部复制持久化状态。

## 3. Dependency Direction

### 3.1 Canonical Direction

允许的逻辑依赖方向：

```text
Runtime / Application Composition
                ↓
Domain Models, Policies, Services and Provider Contracts
                ↓
Repository Interfaces
                ↓ implemented by
Infrastructure Adapters / SQLite / HTTP / Filesystem
```

简写：

```text
Runtime
  ↓
Domain
  ↓
Repository
```

“向下依赖”表示上层可以使用下层公开契约；下层不得反向依赖具体 Runtime 或 UI。

### 3.2 Allowed Dependencies

- Runtime Builder 可以创建 Domain Service、Provider、Repository Adapter 和 Orchestrator；
- Application Service 可以依赖 Domain Model、Policy 和 Repository Interface；
- Builder / Assembler 可以依赖只读 Provider 和 Domain Context Builder；
- Domain Service 可以依赖同一 Domain 的 Repository Interface；
- Infrastructure 可以实现 Domain 定义的 Repository/Provider Contract；
- Desktop Main 可以依赖 Backend/Voice HTTP Client 和 IPC Adapter；
- Renderer 可以依赖 preload 暴露的最小安全 API；
- Voice Server API 可以依赖 Voice Service/Provider，不得依赖 Backend Runtime。

### 3.3 Forbidden Dependencies

禁止：

- Repository 或 Infrastructure 反向导入 Runtime、ChatService、Agent 或 UI；
- Domain Model 依赖 FastAPI、Electron、SQLite、HTTP Client 或文件系统；
- ContextAssembler、Prompt Formatter、Generator 或 Trigger Source 直接访问数据库；
- AgentController 直接依赖 Memory/Relationship/Emotion 的具体 Repository；
- Voice Server 依赖 Backend Identity/Memory 数据库；
- Desktop Renderer 直接访问 Backend、Voice Server、Node API、进程或文件系统；
- Avatar Renderer 或 Hardware Adapter 直接修改 Domain Repository；
- 跨 Domain 直接写入对方数据表；
- 为方便调用而绕过 Service、Provider、Builder、Port 或 Repository Interface。

### 3.4 Cross-domain Collaboration

跨 Domain 只能通过明确契约协作：

- 读取：Provider；
- 状态变化：所属 Domain Service；
- 上下文聚合：Builder / Assembler；
- 决策：Policy；
- 外部能力：Port / Adapter；
- 持久化：Repository Interface；
- 服务间通信：稳定 API/Client Contract。

任何跨域写操作必须由拥有该数据的 Domain 执行。

## 4. Extension Rules

### 4.1 Extend Before Creating

新增能力时必须先检查现有 Domain、模型、Provider、Service、Policy、Builder、Port 和测试。

优先顺序：

1. 扩展现有接口且保持兼容；
2. 在现有 Domain 内新增清晰子能力；
3. 增加 Adapter 或 Provider 实现；
4. 只有现有 Domain 无法表达且职责确实独立时，才允许提出新 Domain；
5. 新 Domain 必须先有所有权、依赖方向、生命周期和迁移设计。

### 4.2 Explicit Prohibitions

未经 Constitution 修订，禁止新增：

- 新 Identity 系统；
- 新 Memory 系统；
- 新 Personality 真源；
- 新 Agent Context 系统；
- 新 Relationship 或 Emotion 状态来源；
- 新 AvatarState；
- 与 Voice Server VoiceProfile 平行的声音资产真源。

需要新表现形式时，应增加现有模型的兼容视图或 Adapter，而不是复制模型。

### 4.3 Schema Evolution

- Schema 扩展必须保持旧数据可读，除非有明确迁移计划；
- 可选引用优先使用 nullable/optional 字段；
- 新字段必须定义所有者、默认值、验证、序列化和生命周期；
- 不得把临时请求状态写入长期 Schema；
- 不得把外部资源内容复制进 Identity；
- 数据库变更必须由所属 Domain 控制。

### 4.4 Compatibility

- 已公开 API 和已被测试依赖的方法不得静默改变同步/异步语义；
- 迁移应保留 fallback，直至新路径在 Composition Root 中启用并完成等价验证；
- 兼容 Adapter 必须标明非 Canonical；
- fallback 不得伪装真实 Provider 成功；
- 明确选择真实 Provider 时，失败必须明确传播，不得静默降级 Mock。

### 4.5 New Capability Checklist

任何新能力在编码前必须回答：

1. 属于哪个现有 Domain？
2. Canonical Source 是什么？
3. 谁可以读取，谁可以修改？
4. 通过哪个 Provider/Service/Port 访问？
5. Runtime Context 由哪个 Builder/Assembler 创建？
6. 成功提交边界是什么？
7. 失败是 fail-open 还是 fail-closed？
8. 是否破坏旧接口或创建平行来源？
9. 是否有 TDD 覆盖和全量回归证据？

无法回答时不得开始实现。

## 5. Runtime Rules

### 5.1 Context Creation

Runtime Context 只能由明确的 Builder / Assembler 创建。

包括但不限于：

- `PersonalityContextBuilder`；
- `ContextAssembler`；
- `RelationshipContextBuilder`；
- `EmotionContextBuilder`；
- `ProactiveContextBuilder`；
- Voice/Avatar 对应的 Context 或 Candidate Builder/Policy。

禁止：

- Controller、Renderer、Repository 或 LLM Provider 临时拼装 Context；
- 将 Context 持久化为第二数据源；
- 在不同调用点复制 Context 装配逻辑；
- 为复用 Reactive Chat 而伪造用户消息。

### 5.2 AgentContext

- `AgentContext` 是请求级运行时视图，不是数据库模型；
- 默认生产路径必须由 `ContextAssembler` 装配；
- Orchestrator 负责流程，不应持续膨胀为所有 Context 的构造者；
- AgentController 不得直接读取业务 Repository；
- Tool Loop 可以产生多个 Agent decision，但不得重复提交请求级 Domain State。

### 5.3 Prompt Ownership

Domain 不得直接拼最终 Prompt。

- Domain Model 只描述事实和状态；
- Builder / Assembler 只构造结构化 Context；
- Prompt Formatter 或专用 Generator 负责文本格式化；
- LLM Provider 只负责执行生成；
- Prompt 不得成为 Identity、Memory、Relationship 或 Emotion 真源；
- Voice Server 不得生成 Backend Agent 的 Canonical Personality Prompt。

专用 Prompt（例如 Proactive Prompt）必须位于其应用/生成边界内，并从 Canonical Context 读取数据，不得直接访问 Repository。

### 5.4 Transaction and Candidate Rules

- User Message、Assistant Message 和状态提交必须有明确顺序；
- Relationship、Emotion Candidate、Avatar Candidate 只能在规定成功边界后提交；
- LLM、Agent、请求或 Assistant 消息保存失败时，不得产生虚假长期状态变化；
- Candidate 只存在于当前请求生命周期；
- Candidate 不得被缓存为全局状态；
- 可选状态提交失败可按设计 fail-open，但必须记录诊断且不得覆盖文字结果。

### 5.5 Proactive Runtime

- Trigger Source 只产生 `TriggerSignal | None`；
- Policy 只做确定性决策；
- ProactiveContextBuilder 只聚合只读 Provider；
- Generator 只负责 Context → Text；
- Delivery Port 只负责投递边界；
- Proactive Engine 不得调用 ChatService 模拟用户输入；
- 在用户授权、频率控制、静默时段和幂等机制完成前，不得默认启用生产主动投递；
- LLM 失败不得 fallback 为伪造自然消息并继续投递。

### 5.6 Voice and Desktop Runtime

- Desktop Renderer 只能通过 preload 安全 API 调用能力；
- Electron Main 拥有 HTTP、IPC、进程和 Voice Server 生命周期；
- Voice Server 只返回语音能力结果，不修改 Backend Domain；
- TTS/Playback 失败不得回滚 Chat、Memory、Relationship、Emotion 或 Avatar；
- Desktop 和 Hardware 只能消费 Voice/Avatar Context，不推理 Personality 或 Emotion。

### 5.7 Failure Semantics

每个跨域调用必须声明失败语义：

- Reactive Chat 的可选 Context 读取通常 fail-open；
- 未经授权的 Proactive Decision 应 fail-closed；
- 明确选择真实 Provider 时配置/加载失败应明确报错；
- Delivery 失败只影响交付结果，不修改其他 Domain；
- Repository 写失败不得被误报为成功提交。

## 6. Enforcement

### 6.1 Design Review

任何跨 Domain 变更必须在设计或实施计划中包含：

- 所有权说明；
- 依赖方向；
- 数据流；
- 持久化与 Candidate 边界；
- 兼容策略；
- 非目标；
- 测试与验证命令。

### 6.2 Code Review

Review 必须检查：

- 是否创建重复 Domain；
- 是否绕过 Provider/Service/Builder/Port；
- 是否由非所有者修改状态；
- 是否把 Runtime Context 当持久化来源；
- 是否在 Domain 中拼 Prompt；
- 是否破坏同步/异步或 API 兼容；
- 是否将 Future 描述为 Current；
- 是否保留用户已有未提交改动。

### 6.3 Tests

- 新行为必须优先 TDD；
- Domain Model 必须覆盖验证和不可变约束；
- Service 必须覆盖成功、失败和提交边界；
- Builder 必须覆盖 Provider 调用和引用保持；
- Adapter/Port 必须覆盖边界契约；
- 迁移必须覆盖旧数据和旧接口；
- 完成声明前必须运行相关专项测试、全量回归和 `git diff --check`。

## 7. Constitution Amendment Rule

本文档不能被普通功能实现隐式修改。

需要改变 Canonical Source、Domain Ownership、Dependency Direction 或 Runtime Rule 时，必须：

1. 明确提出 Constitution Amendment；
2. 说明当前规则为何无法满足需求；
3. 比较至少两个可选方案；
4. 给出迁移、兼容和回滚策略；
5. 获得明确批准；
6. 先更新本文档，再实施代码；
7. 禁止以“临时实现”为由绕过规则。

## 8. Constitutional Summary

Companion 的最高架构原则是：

```text
One Domain
    ↓
One Canonical Source
    ↓
Explicit Provider / Service / Builder / Port
    ↓
One-way Dependency
    ↓
Request-safe Runtime Context
```

最终边界：

```text
Backend owns cognition and Canonical Identity
app.memory owns long-term Memory
Relationship owns relationship state
Emotion owns Companion emotional state
Voice Server owns voice capability assets
Avatar Domain owns Avatar runtime state
Context Builders assemble; they do not own
Prompt Formatters format; they do not own
Desktop and Hardware present; they do not own
```
