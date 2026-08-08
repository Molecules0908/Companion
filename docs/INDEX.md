# Companion Documentation Index

本索引是 Companion 文档体系的统一入口，帮助新开发者、Codex、AI Agent 和未来维护者快速定位项目知识。它只提供导航，不替代各专题文档；阅读时必须注意文档中的 **Current**、**Design Complete** 与 **Planned / Future** 状态。

## 1. Start Here

推荐按以下顺序阅读：

1. [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)
   了解 Companion 的项目定位、当前真实架构、Domain Ownership、已完成能力和当前阶段。
2. [ARCHITECTURE_CONSTITUTION.md](ARCHITECTURE_CONSTITUTION.md)
   了解项目最高架构约束，包括 Single Source of Truth、Domain 边界、依赖方向和扩展规则。
3. [AI_DEVELOPMENT_PROTOCOL.md](AI_DEVELOPMENT_PROTOCOL.md)
   了解开发者、Codex 与其他 AI Agent 在分析、设计、实现、测试和交付时必须遵守的流程。
4. [ROADMAP.md](ROADMAP.md)
   了解 Companion 当前所处阶段、已完成基础、当前剩余闭环以及长期演进方向。

补充阅读：[COMPANION_ARCHITECTURE.md](COMPANION_ARCHITECTURE.md) 汇总当前仓库结构、主要服务及跨模块调用关系。

## 2. Architecture Decisions

核心架构决策记录位于 [`docs/ADR/`](ADR/)。ADR 解释某项决策为何成立、拒绝了哪些替代方案，以及决策带来的后果；它们不是可随实现细节任意覆盖的临时说明。

- [ADR-001 Identity Source](ADR/001_identity_source.md)：确定 Backend `CompanionProfile` 是 Identity 唯一真源，Voice Server Character 不承担 Canonical Identity 职责。
- [ADR-002 Memory Architecture](ADR/002_memory_architecture.md)：确定 `app.memory` 是唯一生产 Memory 架构，旧 Memory 模块仅作为兼容层。
- [ADR-003 Context Assembler](ADR/003_context_assembler.md)：确定 `ContextAssembler` 是 Runtime Context 的生产装配边界，并说明与 Orchestrator fallback 的迁移关系。
- [ADR-004 Proactive Boundary](ADR/004_proactive_boundary.md)：确定 Proactive Engine 独立于 `ChatService`，避免伪造用户回合和污染响应式事务语义。
- [ADR-005 Proactive Runtime](ADR/005_proactive_runtime.md)：确定生产主动行为使用独立 `ProactiveRuntime`、Proactive-owned operational state 与显式 Trigger ingress。

## 3. Domain Documentation

### Identity

- [IDENTITY_ARCHITECTURE.md](IDENTITY_ARCHITECTURE.md)：分析 Backend Canonical Identity 与 Voice Server Character 的当前关系和未来统一方向。
- [IDENTITY_REFERENCE_SCHEMA_V0.1.md](IDENTITY_REFERENCE_SCHEMA_V0.1.md)：定义 Identity 对 Voice、Avatar 等能力的轻量引用 Schema 与 Ownership Boundary。

Identity 文档回答“Companion 是谁”，并明确 `CompanionProfile`、Personality、Behavior Rules 和外部能力引用之间的职责。

### Memory

- [MEMORY_ARCHITECTURE.md](MEMORY_ARCHITECTURE.md)：记录当前生产 Memory 架构、兼容层、写入与检索流程及未来统一方向。
- [MEMORY_LIFECYCLE_ARCHITECTURE.md](MEMORY_LIFECYCLE_ARCHITECTURE.md)：设计 metadata-first 生命周期、去重、冲突、老化和容量治理；其中未落地部分属于 Future。

Memory 文档回答“用户过去发生了什么”，并保持与 Identity、Relationship 和 Emotion 的边界分离。

### Agent Runtime

- [AGENT_CONTEXT_ARCHITECTURE.md](AGENT_CONTEXT_ARCHITECTURE.md)：说明 AgentContext 的当前来源、装配职责和 `ContextAssembler` 设计。
- [AGENT_CONTEXT_LIFECYCLE.md](AGENT_CONTEXT_LIFECYCLE.md)：说明一次请求中的 Static Identity、Long-lived State、Request State、Capability Reference 与持久化边界。

Agent Runtime 文档描述 Context 如何被读取、组合并交给 Prompt Formatter 和 LLM，而不是定义新的 Domain 真源。

### Proactive

- [PROACTIVE_BEHAVIOR_ARCHITECTURE.md](PROACTIVE_BEHAVIOR_ARCHITECTURE.md)：设计 Trigger、Policy、Context、Message Generation 与 Delivery Port 的主动行为边界。
- [PROACTIVE_RUNTIME_ARCHITECTURE.md](PROACTIVE_RUNTIME_ARCHITECTURE.md)：定义独立 Proactive Runtime、授权/频控/幂等状态、显式 ingress、生产装配与迁移边界。

当前 Proactive 已具备状态感知的独立 Runtime、显式 ingress 和可选生产装配；持久化 State Adapter、生产调度、真实 Delivery 和用户反馈闭环仍属于 Current / Remaining 或 Planned / Future。

### Voice

**Status: Future Documentation**

根 `docs/` 当前没有统一的 Voice Domain 架构文档。Voice Server 已有 ASR、TTS、Voice Profile 和音频生成能力，但在建立跨模块 Voice 文档时，必须保持以下边界：Backend 拥有 Identity 与 Voice Reference，Voice Server 拥有 Voice Profile 和音频能力，Desktop 只通过安全 IPC 消费能力。

未来 Voice 文档应基于当前真实实现补充 Provider、Profile、API、Desktop Bridge、错误隔离和部署边界，不得把 Voice Server Character 描述为 Canonical Identity。

## 4. Development Workflow

开发新能力应遵循以下流程：

```text
Roadmap
  ↓
Architecture Analysis
  ↓
ADR / Design
  ↓
Implementation
  ↓
Test
  ↓
Documentation Update
```

具体要求以 [AI_DEVELOPMENT_PROTOCOL.md](AI_DEVELOPMENT_PROTOCOL.md) 为准，并在开始实现前核对 [ARCHITECTURE_CONSTITUTION.md](ARCHITECTURE_CONSTITUTION.md)。如果任务改变 Domain Ownership、Single Source of Truth、依赖方向或 Runtime 边界，必须先新增或更新 ADR。

## 5. Current Project Stage

当前阶段：**v0.5 Living Companion**。

当前重点是完成已有认知与主动行为基础的真实闭环：

```text
Production Integration
  ↓
Real Delivery
  ↓
Voice Expression
  ↓
Feedback Loop
```

当前 Proactive Domain 已有 Trigger、Policy、Context Builder、Generator 和 Delivery Port 基础，但尚未形成真实用户主动交互闭环。v0.6 Self Improving Companion、v0.7 Physical Companion 与 v1.0 CompanionOS 均属于 Planned / Future 或 Vision / Future，详见 [ROADMAP.md](ROADMAP.md)。

## 6. Documentation Rules

- 必须明确区分 **Current**、**Design Complete** 和 **Planned / Future**，不得将接口、Fake Adapter 或设计文档描述为生产能力。
- 架构决策发生变化时必须新增 ADR；既有决策被替代时应保留历史记录并标明状态，不得静默改写原因。
- 新 Domain 必须先完成 Ownership、Canonical Source、依赖方向和边界风险审查。
- 不删除历史设计记录；过时文档应标注 superseded 状态并链接替代文档。
- 架构变化后应同步检查 `PROJECT_CONTEXT.md`、本索引、相关 Domain 文档、ADR 和 `ROADMAP.md`。
- 文档中的路径、API、Runtime Flow 和完成状态必须以当前真实代码与 Composition Root 为依据。
