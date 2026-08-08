# Companion Roadmap

## Document Purpose

本文档描述 Companion 从当前 Foundation 到长期 Companion Platform 的演进路径。

它不是 Sprint Backlog、Issue 列表或提交计划。各阶段表达的是产品能力、架构成熟度和可验证闭环。具体实现仍需遵守：

- `docs/PROJECT_CONTEXT.md`；
- `docs/ARCHITECTURE_CONSTITUTION.md`；
- `docs/AI_DEVELOPMENT_PROTOCOL.md`；
- 对应 Domain 的设计与测试。

状态定义：

- **Completed**：当前代码已具备阶段要求的核心基础能力；
- **Current**：当前演进阶段，已有部分能力但闭环尚未完成；
- **Planned / Future**：规划方向，当前不能描述为已实现；
- **Vision / Future**：长期愿景，尚不构成近期实现承诺。

版本阶段是能力成熟度标记，不替代各模块已有的历史版本文档。

## Evolution Overview

```text
v0.1 Foundation
      ↓
v0.5 Living Companion
Reactive → Reactive + Proactive
      ↓
v0.6 Self Improving Companion
Observe → Evaluate → Adapt
      ↓
v0.7 Physical Companion
Software Runtime → Embodied Interaction
      ↓
v1.0 CompanionOS
Single Companion → Extensible Companion Platform
```

## v0.1 Foundation

**Status: Completed**

### Goal

建立 Companion 的基础架构、核心 Domain 边界和可持续扩展的 Runtime，使系统能够从简单聊天应用演进为长期 AI Companion。

### Completed Capabilities

#### Backend Foundation

- Python Backend application foundation；
- API、Application、Domain、Infrastructure 分层基础；
- Runtime Builder / Composition Root；
- SQLite 本地持久化基础；
- Provider、Service、Repository、Policy、Builder 等边界模式。

#### Agent Runtime

- AgentController、AgentLoop 和 ConversationOrchestrator；
- LLM Provider 抽象与实现边界；
- Tool Registry、Tool Executor 和 Tool Provider；
- Planning、Task 和 Execution 基础；
- Conversation 存储与 Chat 事务边界。

#### Domain Boundary

- Identity、Memory、Relationship、Emotion、Context、Voice、Avatar 等领域职责已建立；
- Architecture Constitution 定义 Single Source of Truth；
- AI Development Protocol 定义后续开发门禁；
- Backend、Voice Server、Desktop 和 Frontend 的服务边界已明确。

#### Identity

- `CompanionProfile` 作为 Canonical Identity；
- Personality Traits、Speaking Style 和 Behavior Rules；
- VoiceReference 与 AvatarReference；
- `PersonalityContextBuilder`；
- `IdentityResolver` 与 `ResolvedIdentity`；
- 旧 PersonalityProfile 兼容 Adapter。

#### Memory

- `app.memory` Canonical Memory Domain；
- Memory Entity、Type、Repository 和 SQLite persistence；
- MemoryService 与 AgentMemoryProvider；
- MemoryIntelligenceService；
- MemoryPolicy、MemoryDecision 和 importance evaluation；
- query-aware MemoryRetriever；
- 旧 Memory 路径的兼容边界。

#### Relationship

- 按 user_id 隔离的 RelationshipState；
- Relationship Repository、Provider、Service 和更新策略；
- Assistant 回复成功后的关系更新边界；
- fail-open 状态更新语义。

#### Emotion

- Companion Emotion 与用户情绪检测职责分离；
- 按 user_id 隔离的 Companion EmotionState；
- Emotion Provider、Policy、ContextBuilder、Service 和 SQLite Repository；
- 请求级 Candidate 与成功提交边界。

#### Context Architecture

- `AgentContext` 请求级运行时视图；
- `ContextAssembler`；
- 默认 Runtime Builder 已注入 ContextAssembler；
- Personality、Memory、Relationship、Emotion 和 Conversation Provider 聚合；
- Prompt Formatter 与 Domain Context 分离；
- 旧装配 fallback 保持迁移兼容。

### Foundation Outcome

v0.1 使 Companion 具备可靠的响应式认知基础：

```text
User Input
    ↓
Canonical Domains
    ↓
Context Assembly
    ↓
Agent Runtime
    ↓
Response
```

该阶段完成的是结构和核心运行能力，不代表主动行为、自我优化或硬件闭环已经完成。

## v0.5 Living Companion

**Status: Current**

### Goal

让 Companion 从纯 Reactive Chat 进化为受控的：

```text
Reactive + Proactive Companion
```

系统不仅能在用户发起消息后响应，还能在明确授权、上下文充分、频率受控的前提下发现值得关注的信号，理解关心用户的原因，并通过适当交互表面主动表达。

### Completed Foundation

以下能力已在当前代码中实现：

#### Identity System

- Canonical CompanionProfile；
- Identity References；
- IdentityResolver；
- Personality Context。

#### Memory System

- 长期 Memory 存储；
- Memory Policy 与 Importance；
- query-aware Retrieval；
- AgentContext 接入。

#### Relationship Domain

- 持久化 RelationshipState；
- Read Provider 与 Update Service；
- 成功互动后的更新边界。

#### Emotion System

- 持久化 Companion EmotionState；
- Request Candidate；
- Emotion Context；
- 成功回复后的 Candidate commit。

#### ContextAssembler

- 默认生产 AgentContext 装配路径；
- Provider 驱动的 Context 读取；
- Runtime 与 Prompt 职责分离。

#### Agent Context Lifecycle

- Static Identity、Long-lived State、Request State 和 Capability Reference 分类；
- Chat、Candidate 和 Persistence 边界；
- fallback 兼容路径与生产装配事实。

#### Proactive Trigger System

- TriggerSignal；
- TIME、MEMORY、RELATIONSHIP、EMOTION 类型；
- MemoryTriggerSource；
- RelationshipTriggerSource；
- EmotionTriggerSource；
- priority 与 silent 决策输入。

#### Proactive Context Builder

- 不可变 ProactiveContext；
- IdentityResolver、MemoryProvider、RelationshipProvider 和 EmotionProvider 聚合；
- query-aware Memory 读取；
- 不直接访问 Repository。

#### Proactive LLM Generator Interface

- 同步 `ProactiveMessageGenerator`；
- 异步 `AsyncProactiveMessageGenerator`；
- `FakeProactiveGenerator`；
- `LLMProactiveGenerator`；
- 确定性 Proactive Prompt；
- `handle_contextual()` 的同步/异步兼容。

#### Delivery Boundary Foundation

- `ProactiveMessageDeliveryPort`；
- 测试用 `FakeDelivery`；
- Proactive Engine 的 Policy → Context → Generator → Delivery 流程。

### Current / Remaining Capability Gaps

以下能力属于当前阶段的剩余闭环，不是已完成能力：

#### Production Proactive Runtime Integration

**Status: Current Foundation Complete / Durable Integration Remaining**

- [x] 在生产 Composition Root 中可选装配独立 Proactive Runtime；
- [x] 建立明确、可测试的 `submit(trigger)` ingress；
- [x] 默认关闭并由配置与用户授权共同启用；
- [x] 保持 Reactive Chat 与 Proactive Runtime 隔离；
- [x] 定义 consent、quiet hours、cooldown、budget、幂等、lease 和失败行为；
- [ ] 实现持久化 Proactive State Repository Adapter 与重启恢复；
- [ ] 接入 Scheduler 或其他生产 Trigger Adapter。

当前事实：Proactive Domain 已具备独立 Runtime、显式 ingress、state-aware execution、Delivery Record 与生产 Composition 验证。它保持默认关闭；启用时必须显式提供 Delivery Port 和 State Repository Adapter。当前没有 Scheduler、数据库 Adapter 或真实 Delivery，因此不会自动执行，也不具备跨进程持久化。

#### Delivery Pipeline

**Status: Current / Remaining**

- 实现第一个真实 `ProactiveMessageDeliveryPort` Adapter；
- 记录 delivery status 与过期语义；
- 保证失败不修改 Memory、Relationship 或 Emotion；
- 建立 bounded retry 和 message idempotency；
- 不使用 ChatService 伪造用户输入。

#### Desktop Proactive Interaction

**Status: Current / Remaining**

- Desktop Main 侧安全接收主动消息；
- Renderer 只通过 preload 最小 API 消费；
- 用户授权、暂停、静默时段和频率设置；
- foreground/in-app 表达优先于系统级打扰；
- Notification 尚未实现。

#### Voice Expression

**Status: Current / Remaining**

- 将批准后的主动文本与现有 Voice Context/TTS 边界连接；
- 仅在用户允许的模式中朗读；
- TTS 或 Playback 失败不影响主动文本；
- 保持 Voice Server 仅提供 Voice Capability；
- 不让 Desktop 推理 Personality 或 Emotion。

当前已有 Voice Input/Output 基础，但主动消息的 Voice Expression 尚未形成生产闭环。

#### User Feedback Loop

**Status: Current / Remaining**

- 区分 delivered、seen、replied、ignored 和 dismissed；
- 将反馈交给独立策略输入，而不是混入 Memory 内容；
- 不响应时逐步延长 cooldown；
- 明确用户 opt-out；
- 建立内容无关的主动质量诊断。

### v0.5 Completion Boundary

v0.5 完成不等于“系统可以定时发消息”。真正的 Living Companion 闭环必须同时具备：

```text
Signal
  ↓
Contextual Understanding
  ↓
Deterministic Decision
  ↓
Natural Expression
  ↓
Safe Delivery
  ↓
User Feedback
```

必须满足：

- 明确用户授权；
- 静默时段和频率限制；
- per-user 幂等与并发控制；
- 真实 Delivery Adapter；
- 反馈状态；
- Reactive Chat 完全不受 Proactive 失败影响；
- 不创建新的 Identity、Memory、Relationship 或 Emotion 真源。

当前 Proactive 已具备基础链路，但真实用户主动交互闭环尚未完成。

## v0.6 Self Improving Companion

**Status: Planned / Future**

### Goal

让 Companion 在保持架构边界和用户控制的前提下，根据长期使用结果持续优化 Memory、检索、主动行为和表达质量。

Self Improving 不代表自主修改源码、自主训练模型或无约束强化学习。它表示系统通过可观测反馈和确定性/可替换策略逐步改善行为。

### Memory Evolution — Planned / Future

#### Memory Lifecycle Runtime

- 将 Metadata-first Lifecycle 设计转化为生产 Service；
- ACTIVE、SUPERSEDED、EXPIRED、ARCHIVED 状态；
- lifecycle-aware active view；
- 明确维护事务和恢复策略。

#### Conflict Resolution

- exact match 去重；
- subject_key 冲突检测；
- 新 Memory ACTIVE、旧 Memory SUPERSEDED；
- 保留历史和 superseded_by；
- semantic similarity 仍是更远期可替换能力，不默认引入向量数据库。

#### Memory Maintenance

- 类型化 Aging；
- 分类 Capacity；
- Archive 和 retention；
- consolidation；
- content-free lifecycle diagnostics；
- 收敛当前双提取路径。

#### Adaptive Retrieval

- 在 keyword、importance、recency、type policy 基础上调整权重；
- 利用已验证反馈改善 ranking；
- 保持 MemoryRetriever 可替换、只读；
- 不让 ContextAssembler 直接访问 Repository；
- Embedding、Vector DB 和 RAG 不因本阶段名称自动进入范围。

### Behavior Evolution — Planned / Future

#### User Feedback Learning

- 使用 seen/replied/ignored/dismissed 等反馈；
- 学习用户允许的主动交互方式；
- 保持用户可查看、暂停和撤销；
- 不把运营反馈误存为人格或事实 Memory。

#### Proactive Quality Evaluation

- 相关性；
- 时机；
- 重复度；
- 打扰率；
- 回复率；
- 安全性与人格一致性。

#### Frequency Optimization

- per-user cooldown；
- trigger type/subject cooldown；
- quiet hours；
- daily/weekly budget；
- ignored-message backoff；
- 在不确定时默认保持沉默。

#### Preference Adaptation

- 根据明确用户偏好调整语气、长度、语音和主动频率；
- 通过现有 Preference Memory 与 Personality Context 边界消费；
- 用户偏好不得修改 Canonical Companion Personality；
- 适配必须可解释、可重置。

### System Evolution — Planned / Future

#### Runtime Self Evaluation

- 对一次 Agent/Proactive 执行做结果评估；
- 检测 Context 缺失、Provider 失败和错误 fallback；
- 不允许 Runtime 自主修改代码、Schema 或 Constitution。

#### Quality Metrics

- Chat 成功率与延迟；
- Memory retrieval relevance；
- Proactive allow/suppress/delivery outcome；
- Voice/Avatar 表达成功率；
- 不记录用户音频、完整 Prompt 或私人文本作为默认指标。

#### Architecture Validation

- 自动检查 Single Source of Truth；
- 检查依赖方向和跨层访问；
- 检查 Production Composition Root；
- 检查文档 Current/Future 一致性；
- 将 Constitution compliance 纳入测试和 Review。

### v0.6 Guardrails

全部 v0.6 能力均为 **Planned / Future**。

禁止将 Self Improving 解释为：

- 自主修改源码；
- 无审核数据库迁移；
- 无限制 LLM 自我循环；
- 不透明用户画像；
- 自动改变 Companion Canonical Identity；
- 无法关闭的主动策略；
- 用平行 Memory/Personality 系统实现适配。

## v0.7 Physical Companion

**Status: Planned / Future**

### Goal

将 Companion 的认知与表达能力连接到实体设备，同时保持 Backend Domain 所有权和 Hardware Adapter 边界。

当前 `hardware/` 仅为占位目录，以下能力尚未实现。

### Hardware Interface — Planned / Future

- 统一 Device Capability Contract；
- 设备发现、连接、健康和断线状态；
- Hardware Command Port；
- Hardware Event Adapter；
- 权限、配对和安全边界；
- 本地优先和离线降级。

### Avatar Runtime — Planned / Future Expansion

- 复用统一 AvatarState；
- Desktop Renderer 与 Hardware Renderer 使用相同状态语义；
- 表情、动作、可见性和生命周期映射；
- 不在硬件层创建第二 AvatarState；
- Lip Sync 和复杂动作同步属于后续能力。

Backend/Desktop 已有 Avatar Foundation 和 Runtime Bridge，但完整 Physical Avatar Runtime 仍属于 Future。

### Sensor Input — Planned / Future

- 摄像头、麦克风、触摸、距离和环境传感器 Capability；
- 传感器数据最小化与隐私策略；
- Event Adapter 将设备信号转换为 Backend 可消费事件；
- Sensor 不直接修改 Memory、Emotion 或 Relationship；
- 所有状态变化仍由所属 Domain Service 决定。

### Robot Integration — Planned / Future

- 机器人运动、姿态和执行反馈；
- 安全停止和动作限制；
- Execution Command / Result Contract；
- Agent 不直接控制驱动器；
- 物理动作必须通过可验证的 Capability Layer。

### Device Capability Layer — Planned / Future

```text
Backend Runtime
    ↓
Capability Port
    ↓
Hardware Adapter
    ↓
Device Driver / Robot Runtime
```

- Backend 负责认知与决策；
- Hardware Adapter 负责协议转换；
- Device Runtime 负责设备执行；
- 所有反馈通过事件/结果契约返回；
- Hardware 不拥有 Identity、Memory、Relationship 或 Emotion。

### v0.7 Completion Boundary

Physical Companion 的完成标准不是“设备能动”，而是：

- Capability 可发现；
- 命令可验证、可取消、可超时；
- 状态可观测；
- 安全边界明确；
- 断线不破坏 Backend；
- Desktop/Hardware 表达共享 Canonical Voice/Avatar 引用；
- 不创建硬件侧平行 Domain。

## v1.0 CompanionOS

**Status: Vision / Future**

### Goal

形成完整、可扩展、跨设备但保持用户所有权和领域一致性的 Companion Platform。

CompanionOS 不是传统操作系统内核，而是 Companion Identity、长期 Context、Agent Capability、Voice/Avatar Expression 和多设备交互的统一运行平台。

### Multi-device Support — Vision / Future

- Desktop、移动设备、机器人和环境设备协作；
- 一致 Companion Identity；
- 设备能力发现与路由；
- 跨设备会话连续性；
- 本地优先、明确同步和冲突边界；
- Voice/Avatar 资源按能力引用，不复制完整 Identity。

### Long-term Personal Model — Vision / Future

- 可解释、用户可控的长期 Memory；
- 稳定 Personality 与可调整表达偏好；
- Relationship 和 Emotion 的长期连续性；
- 用户可查看、更正、导出和删除；
- 不建立不可解释的隐式人格副本。

### Plugin Ecosystem — Vision / Future

- Capability Plugin Contract；
- 工具、传感器、设备和表达 Adapter；
- 权限与沙箱；
- 版本与兼容性；
- 插件不得取得 Canonical Domain 所有权；
- 插件只能通过公开 Provider/Port/Tool Contract 工作。

### Autonomous Maintenance — Vision / Future

- Memory maintenance；
- 本地模型和资源健康；
- 数据一致性检查；
- 可恢复任务；
- 用户可见的诊断与控制；
- 不包含未经批准的自主代码修改或无限 LLM 循环。

### Companion Capability Expansion — Vision / Future

- 新工具和专业能力；
- 新 Voice Provider；
- 新 Avatar/Renderer；
- 新 Hardware Adapter；
- 多种交互模式；
- 所有扩展继续遵守 Constitution 和 Single Source of Truth。

### v1.0 Vision Boundary

CompanionOS 的核心不是功能数量，而是所有能力围绕同一个 Companion Identity 和用户 Context 稳定协作：

```text
One Canonical Companion
        ↓
Shared Cognitive Context
        ↓
Replaceable Capabilities
        ↓
Multiple Interaction Surfaces
```

## Roadmap Principles

### 1. Architecture First

任何新能力必须遵守 `docs/ARCHITECTURE_CONSTITUTION.md`。

- 先确定 Domain Ownership；
- 先确认 Canonical Source；
- 先分析依赖方向和提交边界；
- 再设计 Provider、Builder、Service、Policy、Repository 或 Port；
- 架构冲突必须先走 Constitution Amendment。

阶段目标不能成为绕过架构边界的理由。

### 2. Progressive Evolution

优先扩展已有 Domain。

- Foundation → Integration → Runtime → Feedback → Optimization；
- 先完成兼容扩展，再迁移生产路径；
- 先建立 Fake/Interface，再接真实 Provider；
- 先建立受控闭环，再增加自动化；
- 不一次性替换已验证的 Runtime。

### 3. Preserve Single Source of Truth

禁止重复 Identity、Memory、Personality、Relationship、Emotion、Voice Profile、AvatarState 或 Context 系统。

```text
Identity    → CompanionProfile
Memory      → app.memory
Personality → CompanionProfile-derived Context
Relationship→ Relationship Domain
Emotion     → Companion EmotionState
Voice       → Voice Server VoiceProfile
Avatar      → Avatar Domain
```

Runtime Context、缓存、Prompt、Renderer State 和外部引用均不得成为新的 Canonical Source。

### 4. Capability Loop Before Feature Count

优先完成完整能力闭环：

```text
感知
  ↓
理解
  ↓
决策
  ↓
表达
  ↓
反馈
  ↓
学习
```

每一环的含义：

- **感知**：接收用户输入、环境信号或受控 Trigger；
- **理解**：聚合 Identity、Memory、Relationship、Emotion 和 Conversation；
- **决策**：使用明确 Policy/Agent 边界决定行为；
- **表达**：通过 Text、Voice、Avatar 或 Hardware Capability 输出；
- **反馈**：获得 delivered、seen、reply、dismissed 或执行结果；
- **学习**：在用户控制下优化 Memory、Retrieval、Frequency 和 Preferences。

如果表达没有反馈，或决策没有频率控制，则能力尚未闭环，不应通过增加更多 Trigger、模型或 UI 掩盖缺口。

### 5. User Control and Safety

- 主动行为必须 opt-in；
- 用户可以暂停、限制和关闭；
- Memory 可以更正和删除；
- Hardware 行为必须可停止；
- 不确定时优先不打扰；
- 可选能力失败不得破坏核心 Chat；
- 日志和指标默认不记录用户原始内容。

### 6. Evidence-driven Advancement

阶段升级必须以真实代码、生产装配、测试和用户闭环为依据。

禁止：

- 仅因存在接口就标记能力完成；
- 将 Fake Adapter 描述为真实 Delivery；
- 将设计文档描述为 Runtime 实现；
- 将手动测试描述为长期稳定能力；
- 将 Future Roadmap 作为当前 API 承诺。

## Current Position

截至本 Roadmap 创建时，Companion 位于：

```text
v0.1 Foundation       Completed
v0.5 Living Companion Current
v0.6 Self Improving   Planned / Future
v0.7 Physical         Planned / Future
v1.0 CompanionOS      Vision / Future
```

当前最重要的方向不是新增更多 Domain，而是完成 v0.5 的真实主动交互闭环：

```text
Existing Proactive Foundation
        ↓
Production-safe Integration
        ↓
Consent + Frequency Control
        ↓
Real Delivery
        ↓
User Feedback
```

在该闭环完成并获得验证前，v0.6 自我优化、v0.7 硬件和 v1.0 平台能力都应保持 Planned / Future 或 Vision / Future。
