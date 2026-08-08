# ADR-005: Independent Production Proactive Runtime

- Status: Accepted
- Date: 2026-08-08
- Stage: v0.5 Living Companion
- Milestone: Production Proactive Runtime
- Supersedes: None
- Extends: [ADR-004 Proactive Boundary](004_proactive_boundary.md)

## Decision

Companion 将建立独立的 `ProactiveRuntime`，作为生产主动行为的 application runtime、生命周期边界和 operational coordination owner。

`ProactiveRuntime` 通过唯一 Trigger ingress 协调以下流程：

```text
Trigger Ingress
  ↓
Decision
  ↓
Context
  ↓
Generation
  ↓
Delivery
```

它在生产 Composition Root 中可选装配并默认关闭。只有系统能力启用且用户明确 opt-in 后，Trigger 才能进入生成和投递阶段。

Proactive Domain 将拥有三类独立状态：

- `ProactivePreference`：用户 consent、pause、quiet hours、channel 和频率偏好；
- `ProactiveRuntimeState`：cooldown、budget、最近执行和并发 lease；
- `ProactiveDeliveryRecord`：signal/message 幂等、投递状态、attempt、expiry 和 receipt。

这些状态不属于 Memory、Relationship、Emotion 或 Conversation。Proactive Runtime 只能通过公开 Provider/Service 读取 Canonical Domain 数据，不得直接访问其 Repository 或跨域写入。

内部触发原因必须拆分为 `reason_code`、可选 `context_hint` 和 subject reference。用户可见正文只能由 Generator 基于结构化 Context 产生，不能把内部 reason 直接投递。

## Context

ADR-004 已决定 Proactive Engine 独立于 `ChatService`，因为主动触发没有真实用户输入，不能伪造用户回合并污染 Conversation、Memory extraction、Relationship interaction count 或 Emotion/Avatar Candidate 提交语义。

当前代码已具备 Trigger、Policy、Context Builder、同步/异步 Generator、Engine 和 Delivery Port Foundation，但不存在生产 Runtime 生命周期、consent、frequency control、operational state、idempotency 或 delivery state。Proactive Engine 也未由生产 Runtime Builder 装配。

仅把现有 Engine 注册到 `ChatService`、`ConversationOrchestrator` 或一个后台 timer 不能解决这些缺口：

- 后台能力需要独立的启动、停止、恢复、健康和关闭排空；
- 用户授权和静默时段必须在 Context/LLM 调用前 fail-closed；
- 重复扫描、并发 ingress、重启和 retry 需要持久化幂等与 lease；
- Delivery 需要独立状态机，不能复用响应式 Assistant Message 事务；
- Proactive 失败必须与 Reactive Chat 隔离。

`ChatService` 的职责是一个真实用户发起的响应式事务。它保存用户消息、调用 Agent Runtime、保存 Assistant 回复，并在成功边界提交请求级状态。让它拥有后台主动生命周期会模糊“用户回合”和“主动投递”两种不同事实。

`ConversationOrchestrator` 的职责是编排一次 Agent/Conversation 请求中的 Context、LLM、Tool 和输出流程。它不应拥有长期 worker、用户 consent、quiet hours、预算、幂等记录、Delivery retry 或跨请求 lease。将这些职责放入 Orchestrator 会使请求级流程对象变成后台调度器，并扩大其跨域所有权。

因此，Production Proactive Runtime 必须是独立 application boundary：它复用现有 Domain 能力，但拥有自己的运行生命周期和 operational state。

## Alternatives

### 1. Put Proactive Runtime inside ChatService

拒绝。

优点是可以复用现有 API、Conversation persistence 和 Desktop chat response，但代价是必须构造虚假用户输入或创建隐式回合。这会错误触发 Memory extraction、Relationship 更新、Emotion/Avatar Candidate 和用户消息审计，并使主动 Delivery 失败与真实 Chat 事务耦合。

即使给 ChatService 增加“proactive mode”分支，它仍会承担两个不同的事务模型，扩大条件分支并削弱 ADR-004 已建立的边界。

### 2. Put Scheduling and State inside ConversationOrchestrator

拒绝。

优点是 Orchestrator 已能访问 LLM 和 Context 能力，但它是请求级编排器，不是后台 runtime。加入 scheduler、consent、frequency、lease 和 retry 会让它拥有跨请求持久化状态，并混淆 Agent Prompt 与 Proactive Prompt、Chat Output 与 Delivery Port。

这也会使 Proactive 故障更容易影响 Reactive Agent 请求，违反可选能力失败不得破坏核心 Chat 的原则。

### 3. Add a Scheduler that calls the existing ProactiveEngine directly

拒绝作为生产架构；可作为测试性过渡 Adapter。

该方案改动较小，但 Scheduler 会被迫自行实现 consent、频控、幂等、并发和恢复，最终成为一个未命名的 Runtime。多个 ingress adapter 还可能绕过一致决策和状态机。正确边界是所有 Scheduler/Event Adapter 都提交到统一 `ProactiveRuntime` ingress。

### 4. Let Desktop own the Proactive Runtime

拒绝。

Desktop 适合实现 Delivery Adapter 和用户控制界面，但主动决策依赖 Backend Canonical Identity 与用户状态。客户端拥有 Runtime 会复制认知规则、在 Desktop 离线时丢失一致性，并违反 Renderer/Main 与 Backend Domain 的所有权边界。

### 5. Reuse Memory, Relationship, Emotion, or Conversation for Operational State

拒绝。

这些 Domain 分别拥有长期事实、关系数值、Companion 情绪和对话历史。Consent、cooldown、lease、attempt 和 delivery receipt 具有不同语义和生命周期。混入既有 Domain 会制造错误真源、错误生命周期和跨域写入。

### 6. Independent ProactiveRuntime with Proactive-owned State

采用。

该方案增加一个明确 application runtime 和专属 Repository/Service 边界，但能保持响应式事务隔离、统一 ingress、生产幂等、可恢复 Delivery 和用户控制，并允许 Scheduler 与 Delivery Adapter 独立替换。

## Consequences

### Positive

- Reactive Chat 与 Proactive Runtime 具有独立入口、生命周期、事务和失败边界。
- `ChatService` 继续只处理真实用户回合，不需要 proactive mode 或伪造用户消息。
- `ConversationOrchestrator` 保持请求级编排职责，不承担后台 worker 和 operational state。
- 所有 Trigger 来源通过统一 ingress 接受相同 consent、frequency、idempotency 和 concurrency 规则。
- 抑制决策发生在 Context Assembly 和 LLM Generation 之前，降低隐私暴露和无效资源消耗。
- Proactive State 获得清晰的 Domain Ownership，不污染 Memory、Relationship、Emotion 或 Conversation。
- Delivery Adapter 可以独立替换，Desktop、Future Push、Voice 或 Hardware 不取得主动决策所有权。
- Proactive 故障可以 fail-closed 并与核心 Chat 隔离。

### Negative

- 需要新增 Proactive Repository、Service、schema migration 和生命周期管理。
- 需要定义 clock、timezone、quiet-hours、budget、lease 和 retry 的确定性语义。
- Composition Root 必须协调两个独立 Runtime，同时保证 Proactive 启动失败不阻塞 Chat。
- Delivery Record 增加持久化与清理成本，必须设计 retention 和内容最小化。
- 旧 `TriggerSignal.reason` 和同步 `handle()` 需要兼容迁移，不能直接作为生产契约继续扩展。

### Risks and Mitigations

| Risk | Mitigation |
| --- | --- |
| 两个 Runtime 共享 Provider 导致隐藏写入 | Proactive 只依赖只读 Provider；跨域写入禁止 |
| 多 worker 重复投递 | 持久化 idempotency key、原子 claim/lease、Adapter idempotency |
| consent 或状态不可读 | Fail-closed；不生成、不投递 |
| lease 因崩溃永久占用 | 所有 lease 必须有 expiry，并支持安全恢复 |
| Delivery retry 造成过期打扰 | `expires_at`、bounded retry、terminal EXPIRED |
| 日志泄露私人 Context | 默认仅记录 ID、reason code、状态和错误类别 |
| Proactive 启动影响 Chat | 独立 lifecycle、异常隔离、系统默认关闭 |

## Implementation Constraints

后续实现必须满足：

1. Production Composition Root 可选装配 `ProactiveRuntime`，默认不启动主动投递；
2. 用户偏好缺失必须视为未授权；
3. 所有 production trigger adapter 必须经过统一 ingress；
4. consent、quiet hours、frequency 和 idempotency 检查必须先于 Context/Generation；
5. Delivery 状态转换和 claim 必须原子化；
6. Generator 失败不得调用 Delivery；
7. Delivery 失败不得修改 Memory、Relationship、Emotion、Identity 或 Chat transaction；
8. Desktop 只能作为 Delivery/feedback surface，通过 Electron Main 与安全 preload API 消费；
9. 不得将 Fake Delivery 描述为生产 Delivery；
10. 完成声明需要专项测试、全量回归、生产 Composition 证据和文档 Current/Future 一致性。

