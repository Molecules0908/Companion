# ADR-004: Proactive Engine Independent from ChatService

- Status: Accepted
- Date: 2026-08-08

# Decision

Proactive Engine 必须独立于 `ChatService`。主动行为采用独立链路：

`TriggerSignal → ProactivePolicy → ProactiveContextBuilder → ProactiveMessageGenerator → ProactiveMessageDeliveryPort`

`ChatService` 继续只负责由用户输入发起的响应式对话事务。Proactive Engine 不通过伪造用户消息复用 ChatService。

# Context

ChatService 的语义是处理真实用户回合：保存用户消息、调用 Agent Runtime、保存 Assistant 回复，并在成功边界提交 Relationship、Emotion、Avatar 等请求级 Candidate。主动触发没有真实用户输入；若强行进入 ChatService，会污染对话历史、记忆提取、互动计数和状态提交语义。

当前 Proactive Domain 已有 Trigger Sources、Policy、Context Builder、同步/异步 Generator 边界、Engine 和 Delivery Port。它仍缺少生产 Scheduler、真实 Delivery Pipeline 和最终用户主动交互闭环；这些属于后续能力，不改变本 ADR 的边界选择。

# Alternatives

1. **复用 ChatService 发送主动消息。** 拒绝。需要构造虚假用户回合，并可能错误触发 Memory、Relationship、Emotion 和工具循环。
2. **把主动决策放入 ConversationOrchestrator。** 拒绝。Orchestrator 负责单次 Agent 流程，不应拥有触发、频控和投递策略。
3. **由 Desktop 实现 Proactive Engine。** 拒绝。主动决策依赖 Backend 的 Identity 和用户状态；放入客户端会复制认知逻辑并绕过 Backend 边界。
4. **由 Memory、Relationship 或 Emotion Domain 直接投递消息。** 拒绝。这些 Domain 只能产生状态或 Trigger Signal，不负责决策、生成和 Delivery。

# Consequences

- 响应式 Chat 与主动行为拥有独立入口和事务语义，不会互相伪造事件。
- Trigger Source 只转换状态，Policy 只决策，Context Builder 只聚合，Generator 只生成，Delivery Port 只定义投递边界。
- Proactive Engine 不直接写入 Memory、Relationship 或 Emotion，也不负责 Prompt Formatter、Scheduler 或具体投递实现。
- LLM/Generator 失败时不得触发 Delivery；生产失败策略、幂等性、频率控制和用户同意机制需要在后续主动行为运行时中明确实现。
- 未来若需要把主动消息写入 Conversation History，应新增具有明确主动消息语义的提交边界，而不是绕回 ChatService 伪造用户输入。
