# Companion Proactive Runtime Architecture v0.1

## Status

- Stage: **v0.5 Living Companion**
- Milestone: **Production Proactive Runtime**
- Document status: **Design Complete**
- Runtime status: **Current Foundation / Durable Adapters Remaining**
- Related decisions: [ADR-004](ADR/004_proactive_boundary.md), [ADR-005](ADR/005_proactive_runtime.md)

本文档定义 Companion 主动行为基础如何演进为默认关闭、用户授权、频率受控、可恢复且可审计的生产运行时。独立 Runtime、显式 ingress、状态规则和可选生产装配已经实现；Scheduler、持久化 State Adapter、真实 Delivery Adapter 和用户反馈闭环尚未实现。

## 1. Current State

当前 Backend 已具备可独立测试和显式调用的 Proactive Foundation：

| Component | Current responsibility | Current status |
| --- | --- | --- |
| Trigger | `TriggerSignal` 表示 TIME、MEMORY、RELATIONSHIP、EMOTION 信号；Trigger Source 将既有 Domain 状态转换为信号 | Current Foundation |
| Policy | `ProactivePolicy` 根据 priority、silent 等输入作确定性 allow/suppress 决策 | Current Foundation |
| Context | `ProactiveContextBuilder` 通过 IdentityResolver 和只读 Provider 聚合 Identity、Memory、Relationship、Emotion | Current Foundation |
| Generator | 同步/异步 Generator 将 `ProactiveContext` 转换为主动文本；LLM 失败不应继续投递 | Current Foundation |
| Delivery Port | `ProactiveMessageDeliveryPort` 隔离外部投递能力；当前仅有测试用 `FakeDelivery` | Port Current / Production Adapter Missing |

当前基础链路为：

```text
TriggerSignal
  ↓
ProactivePolicy
  ↓ allow
ProactiveContextBuilder
  ↓
ProactiveMessageGenerator
  ↓
ProactiveMessageDeliveryPort
```

当前 Proactive Engine 已由独立 `ProactiveRuntime` 包装，并可在生产 Composition Root 中显式装配。`CompanionRuntime.submit_proactive()` 提供受控 ingress；系统默认关闭，启用时要求显式 Delivery Port 与 State Repository。当前没有 Scheduler，因此不会自动执行。

## 2. Production Gap

### 2.1 Remaining Runtime Lifecycle

`ProactiveRuntime` 已拥有单次显式执行边界和 failure isolation，但尚未实现 Worker 启动、停止、健康、关闭排空、重启恢复和后台任务取消。这些能力随未来 Scheduler/Worker 引入，不能由当前显式 ingress 冒充。

### 2.2 Consent Foundation / Persistence Remaining

`ProactivePreference` 与 consent/pause/channel 规则已经实现；生产主动行为默认关闭，系统级 enable 不能替代用户级授权。当前缺少持久化 Adapter 和用户设置 API/UI。

### 2.3 Frequency Foundation / Persistence Remaining

quiet hours、timezone、per-user cooldown 和 daily budget 已由 `ProactiveStateService` 与 Runtime 执行；trigger type/subject 级 cooldown、持久化恢复和连续忽略退避仍属于后续闭环。

### 2.4 Operational State Foundation / Durable Adapter Remaining

Proactive Domain 已拥有 Preference、Runtime State 和 Delivery Record 模型、Service 与 Repository contracts，可表示评估、投递、预算、cooldown、lease 和暂停状态。当前只有显式注入契约与进程内测试 Adapter，没有数据库 Adapter。

### 2.5 Idempotency Foundation / Cross-process Persistence Remaining

Trigger 已有稳定 `signal_id`，Delivery Repository 定义原子 `create_if_absent`，Runtime State 定义 lease claim。单 Repository 实例内可防止重复与并发执行；跨进程幂等和重启恢复依赖尚未实现的持久化 Adapter。

### 2.6 Delivery State Foundation / Real Adapter Remaining

Delivery Record 和 pending、ready、delivering、delivered、failed、expired 状态转换已经实现，并具有 expiry、bounded retry 与错误分类规则。真实 Delivery Adapter、provider receipt 和异步 retry 执行仍未实现。

## 3. Target Architecture

### 3.1 ProactiveRuntime

新增独立的 `ProactiveRuntime` 作为主动行为的 application runtime 和生命周期所有者。它协调已有 Trigger、Policy、Context、Generator 和 Delivery Port，但不取得 Identity、Memory、Relationship、Emotion、Conversation 或外部 Delivery Transport 的所有权。

`ProactiveRuntime` 的职责：

- 接受经过验证的 Trigger ingress；
- 在任何生成或投递前读取用户授权和运行状态；
- 执行确定性的 consent、quiet-hours、frequency、budget 和 idempotency 决策；
- 为允许的执行创建原子 claim / lease；
- 调用现有 Context Builder 和 Generator；
- 创建并推进 Delivery Record；
- 调用 Delivery Port，并记录结果而不修改认知 Domain；
- 提供启动、停止、健康和恢复边界；
- 输出不含用户原始内容的诊断事件。

`ProactiveRuntime` 不负责：

- 伪造用户消息或调用 `ChatService`；
- 承担一次响应式 Agent 回合的 orchestration；
- 直接读取或写入 Memory、Relationship、Emotion Repository；
- 推理或修改 Canonical Identity；
- 在没有授权时启动自动投递；
- 在 Generator 失败时构造占位自然语言继续投递；
- 实现 Desktop、Push、Voice 或 Hardware 传输细节。

### 3.2 Production Flow

```text
Trigger Ingress
  ↓ validate / normalize / derive idempotency key
Decision
  ├── system enabled
  ├── user consent
  ├── pause / quiet hours
  ├── cooldown / budget
  └── idempotency / concurrency claim
  ↓ allow
Context
  ↓ read-only Provider aggregation
Generation
  ↓ text + message metadata
Delivery
  ↓ Delivery Port
Delivery State
```

抑制决策必须在 Context 构造和 LLM Generation 之前完成，避免未经授权或确定会被抑制的任务读取额外上下文并消耗生成资源。决策不确定、偏好缺失、状态不可读或 claim 失败时默认 fail-closed。

### 3.3 Trigger Ingress

Trigger ingress 是 `ProactiveRuntime` 唯一生产入口。v0.1 先定义显式、可测试的 ingress contract；Scheduler、Domain event adapter 或手动诊断入口只能作为 ingress adapter，不得绕过 Runtime 直接调用 Generator 或 Delivery。

Ingress 输入至少包含：

- `signal_id`：一次信号实例的稳定标识；
- `user_id`；
- `trigger_type`；
- `reason_code`；
- 可选 `context_hint`；
- 可选 `subject_type` / `subject_id`；
- `occurred_at`；
- 可选 `expires_at`；
- 非敏感的策略 metadata。

Ingress 必须验证用户、类型、时间和允许的 metadata。它不接受最终用户可见正文，也不把外部输入直接提升为 Delivery Message。

### 3.4 Lifecycle

`ProactiveRuntime` 生命周期由 Backend Composition Root 管理，并与 Reactive Chat 隔离：

```text
Application startup
  ↓
construct disabled-capable ProactiveRuntime
  ↓
start ingress workers only when system feature is enabled
  ↓
process user only when explicit consent is enabled
  ↓
graceful stop: stop intake → finish/cancel bounded work → release leases
```

- 系统配置默认 `enabled = false`；
- Runtime 构造成功不等于允许发送；
- 用户未授权时所有触发 fail-closed；
- Proactive 启动、执行或关闭失败不得阻止 Chat Runtime 启动或处理用户回合；
- 重启后不得盲目重放过期信号，只有仍有效且未完成的 record 可以按 bounded retry 策略恢复。

### 3.5 Decision Boundary

生产 Decision 是纯规则评估与原子 operational claim 的组合：

1. 验证 system enable；
2. 读取 `ProactivePreference`；
3. 检查 consent、pause、channel permission；
4. 按用户 timezone 检查 quiet hours；
5. 检查 user/type/subject cooldown 和预算；
6. 检查 signal/message idempotency；
7. 原子创建执行 claim；
8. 返回 allow 或稳定的 suppression reason code。

Policy 仍负责确定性规则；Repository/Service 负责原子状态读取与 claim。Policy 不直接访问数据库，Runtime 不把原子性伪装成内存判断。

### 3.6 Failure Semantics

| Failure | Required behavior |
| --- | --- |
| Preference/state unavailable | Fail-closed；不生成、不投递 |
| Duplicate or active lease | Suppress；不重复生成 |
| Optional context provider failure | 按明确策略降级；不得创造虚假状态 |
| Generator failure | 标记执行失败；不得调用 Delivery |
| Delivery temporary failure | 记录失败并按 bounded retry 处理 |
| Delivery permanent failure | 标记 terminal failed；不重试 |
| Message expired | 标记 expired；不得继续投递 |
| Proactive Runtime failure | 隔离故障；Reactive Chat 保持可用 |

任何失败都不得修改 Memory、Relationship、Emotion 或 Canonical Identity。默认日志只记录 ID、类型、状态、reason code、延迟和错误类别，不记录 memory 原文、完整 Context、Prompt 或生成正文。

## 4. Domain Ownership

Proactive Domain 拥有主动行为的偏好、运行抑制状态、执行 claim、幂等记录和 Delivery lifecycle。

| Data | Owner | Readers / writers |
| --- | --- | --- |
| ProactivePreference | Proactive Domain | 用户设置接口写；Runtime/Policy 读 |
| ProactiveRuntimeState | Proactive Domain | Runtime Service 原子读写 |
| ProactiveDeliveryRecord | Proactive Domain | Runtime/Delivery Service 创建和推进 |
| Identity / Personality | Identity Domain | Proactive Context 只读 |
| Memory | `app.memory` | Trigger/Context 通过公开 Provider 或事件只读 |
| RelationshipState | Relationship Domain | Trigger/Context 只读 |
| EmotionState | Emotion Domain | Trigger/Context 只读 |

### 4.1 Proactive State Is Not Memory

主动消息是否发送、何时发送、是否被忽略、cooldown 和 delivery attempt 是运行事实，不是“用户过去发生了什么”的长期语义 Memory。它们不得保存为 Memory Entity，也不得通过 Memory lifecycle 管理。

### 4.2 Proactive State Is Not Relationship

频率预算、最近主动投递和用户授权不是 familiarity、trust、affection 或 interaction count。主动消息仅在未来定义明确的用户反馈语义后，才可通过 Relationship Service 产生受控影响；Delivery 本身不得直接更新 Relationship。

### 4.3 Proactive State Is Not Emotion

quiet hours、pause、suppression、retry 和 Delivery 状态不是 Companion Emotion。Proactive 可以读取 Emotion Context 或接收 Emotion Trigger，但不得把投递结果写入 Emotion Repository。

### 4.4 Persistence Boundary

三个状态模型可以由同一个 Proactive Repository/SQLite 数据库承载，但必须保持不同生命周期和写入语义。不得为了复用现有数据库而把它们塞入 Memory、Relationship、Emotion 或 Conversation 表。

## 5. State Model

以下是逻辑模型；字段名称和存储 Schema 可在实施计划中细化，但不得改变所有权和生命周期。

### 5.1 ProactivePreference

按 `user_id` 隔离的用户控制真源。

| Field | Meaning |
| --- | --- |
| `user_id` | 用户标识和唯一作用域 |
| `enabled` | 明确 opt-in；默认 false |
| `paused_until` | 可选暂停截止时间；支持无限暂停的明确表示 |
| `timezone` | quiet-hours 计算所需 IANA timezone |
| `quiet_hours` | 本地时间段；必须定义跨午夜语义 |
| `allowed_trigger_types` | 用户允许的 Trigger 类型集合 |
| `allowed_channels` | 用户允许的 Delivery channel 集合 |
| `minimum_cooldown` | 用户级最小间隔 |
| `daily_budget` | 每本地日最大主动投递数量 |
| `created_at` / `updated_at` | 审计和并发控制时间 |
| `version` | optimistic concurrency / schema evolution |

约束：缺失记录等价于未授权；配置解析失败等价于 disabled；用户可以查看、修改、暂停和关闭。

### 5.2 ProactiveRuntimeState

按用户及可选 type/subject scope 保存的短期 operational state。

| Field | Meaning |
| --- | --- |
| `user_id` | 状态所属用户 |
| `scope_type` / `scope_key` | USER、TRIGGER_TYPE 或 SUBJECT 范围 |
| `last_evaluated_at` | 最近评估时间 |
| `last_allowed_at` | 最近通过决策时间 |
| `last_delivered_at` | 最近成功投递时间 |
| `budget_window_start` / `delivered_count` | 当前预算窗口及计数 |
| `cooldown_until` | 当前 scope 的抑制截止时间 |
| `lease_id` / `lease_expires_at` | per-user 或 per-subject 并发 claim |
| `updated_at` / `version` | 原子更新和冲突检测 |

Runtime State 不保存生成正文或 Domain 快照。租约必须有过期时间，使崩溃后能够恢复；预算只在定义的成功状态下计数，默认以成功 accepted/delivered 语义为准，不以 LLM generation 计数。

### 5.3 ProactiveDeliveryRecord

每次被允许执行的主动消息拥有独立记录。

| Field | Meaning |
| --- | --- |
| `delivery_id` | 主动投递唯一标识 |
| `signal_id` | 来源 Trigger Signal 标识 |
| `idempotency_key` | 防止同一用户/subject/window 重复处理 |
| `user_id` | 目标用户 |
| `trigger_type` | Trigger 类型 |
| `reason_code` | 稳定、非用户正文的触发原因 |
| `subject_type` / `subject_id` | 可选 Domain 引用，不复制 Domain 内容 |
| `channel` | 选择的 Delivery channel |
| `status` | Delivery lifecycle 状态 |
| `attempt_count` / `next_attempt_at` | bounded retry 控制 |
| `created_at` / `expires_at` / `updated_at` | 生命周期时间 |
| `delivered_at` | 成功投递时间 |
| `provider_message_id` | 可选外部 Adapter receipt |
| `error_code` | 内容无关的失败分类 |

v0.1 状态机：

```text
PENDING
  ↓ generation succeeds
READY
  ↓ adapter claim
DELIVERING
  ├── DELIVERED
  ├── FAILED_RETRYABLE → READY (bounded retry)
  ├── FAILED_TERMINAL
  └── EXPIRED
```

`DELIVERED`、`FAILED_TERMINAL`、`EXPIRED` 是 terminal states。状态转换必须由 Proactive Service 原子完成。Future feedback states（seen、replied、dismissed、ignored）可以引用 `delivery_id` 扩展，但不属于本 Milestone 的已实现承诺。

生成正文属于 Delivery payload，可加密或按最小保留期存储；其保留策略必须在真实 Adapter 设计时明确。正文不得进入默认日志或幂等 key。

## 6. Reason Separation

当前 Foundation 的 `reason` 同时承担策略原因、Memory retrieval query 和兼容路径可见正文，生产运行时必须拆分这些职责。

### 6.1 reason_code

稳定、有限枚举、内容无关，例如：

- `memory.follow_up_due`；
- `relationship.inactivity_threshold`；
- `emotion.check_in_candidate`；
- `time.scheduled_check_in`。

`reason_code` 用于 Policy、诊断、指标和审计，不得包含 Memory 原文或最终消息。

### 6.2 context_hint

可选的请求级检索提示，仅供 `ProactiveContextBuilder` 使用：

- 必须与 Trigger subject 对齐；
- 不作为最终用户可见正文；
- 不进入默认日志或指标；
- 可以为空；为空时由 Builder 使用 reason code 与 subject reference 构造受控 query；
- 生命周期限于本次 Context Assembly，不成为新真源。

### 6.3 Subject Reference

使用 `subject_type` 和 `subject_id` 引用触发来源，例如 Memory ID、Relationship user scope 或 Emotion state version。Reference 只用于重新读取 Canonical Domain 数据和生成幂等 scope，不复制 Domain 内容。

```text
TriggerSignal
├── reason_code       operational meaning
├── context_hint      request-scoped retrieval aid
└── subject reference canonical-domain pointer
```

Generator 只能从结构化 `ProactiveContext` 产生用户可见正文。生产 Runtime 不使用兼容 `handle()` 将内部 reason 直接投递。

## 7. Migration Plan

迁移遵循 Foundation → Integration → Runtime → Delivery 的渐进路径，不一次性替换现有已测试接口。

### Phase 1 — Contracts and State Foundation

- 扩展 Trigger contract，引入 `signal_id`、`reason_code`、`context_hint` 和 subject reference；
- 为旧 `reason` 提供明确的兼容 Adapter，标注非生产路径；
- 定义 `ProactivePreference`、`ProactiveRuntimeState`、`ProactiveDeliveryRecord`；
- 定义 Repository、Service、clock 和 idempotency contracts；
- 先用测试覆盖缺失 consent、重复 signal、租约冲突、quiet hours 和状态转换。

### Phase 2 — Independent ProactiveRuntime

- 创建独立 `ProactiveRuntime`；
- 建立显式 ingress 和 lifecycle；
- 在生成前执行 consent/frequency/idempotency decision；
- 注入已有 Context Builder、Generator 和 Delivery Port；
- 保持系统配置默认关闭；
- 验证 Proactive 全部失败路径不影响 Chat Runtime。

### Phase 3 — Production Composition

- 在 Backend Composition Root 中可选装配 ProactiveRuntime；
- 复用现有 Canonical Provider/Service，不创建平行 Domain；
- Runtime 构造与 worker start 分离；
- 增加 startup/shutdown、health 和恢复测试；
- 仍使用 recording/fake Delivery 验证 production-safe integration，不宣称真实 Delivery 完成。

### Phase 4 — First Real Delivery Adapter

- 基于稳定 Port 实现第一个真实 Desktop-oriented Adapter；
- 定义 accepted/delivered、timeout、expiry、bounded retry 和 receipt；
- Desktop Main 管理网络/事件连接，preload 暴露最小订阅 API，Renderer 只消费；
- Delivery 失败不写 Memory、Relationship 或 Emotion；
- 完成端到端幂等与断线恢复验证后，才把真实 Delivery 标记为 Current。

### Phase 5 — Feedback and Expression Expansion

- 以 `delivery_id` 接入 seen、replied、dismissed、ignored；
- 将反馈交给 Proactive policy/state，不误存为 Memory 内容；
- 在明确用户语音授权后连接 Voice Expression；
- TTS/Playback 失败不回滚文本 Delivery；
- 反馈学习和自适应优化仍按 Roadmap 保持后续阶段边界。

### Compatibility and Rollback

- 保留现有 Engine 和 Generator 契约，直到新 Runtime 生产装配及等价测试完成；
- 旧同步 `handle()` 仅作为兼容/测试路径，不进入生产 ingress；
- 系统 feature flag 可停止新 ingress 和 worker，而不影响 Chat；
- schema migration 必须保持记录可读并支持关闭 Runtime 后安全回滚应用版本；
- 不以 fallback Fake Delivery 冒充真实 Adapter 成功。

## 8. Design Invariants

Production Proactive Runtime v0.1 必须始终满足：

1. 默认关闭，缺失 consent 时 fail-closed；
2. 独立于 `ChatService` 和 `ConversationOrchestrator`；
3. Policy 先于 Context 和 Generation；
4. per-user/subject 幂等和并发 claim 在生成前建立；
5. Proactive operational state 只归 Proactive Domain；
6. Delivery 失败不修改任何认知 Domain；
7. Generator 失败绝不继续投递；
8. Trigger 内部原因与用户可见正文分离；
9. Proactive 故障不破坏 Reactive Chat；
10. 只有真实 Composition、Adapter、测试和用户闭环存在时，才更新 Current 状态。
