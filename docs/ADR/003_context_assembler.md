# ADR-003: ContextAssembler as the Runtime Context Assembly Boundary

- Status: Accepted
- Date: 2026-08-08

# Decision

运行时上下文装配从 `ConversationOrchestrator` 中拆分到独立 `ContextAssembler`。默认 Runtime Builder 创建并注入 `ContextAssembler`，使其成为生产 AgentContext 的装配边界。

迁移期间保留 `ConversationOrchestrator` 的旧装配 fallback，以维持兼容性；fallback 不是新的推荐扩展点。

# Context

随着 Identity、Personality、Memory、Relationship、Emotion、Conversation 以及能力引用进入运行时，Orchestrator 内部的装配逻辑持续增长。流程编排、数据读取和上下文组合混在同一组件中，会降低可测试性并使新 Domain 更容易跨层耦合。

`ContextAssembler` 不拥有数据，也不访问具体数据库。它通过已有 Resolver/Provider 读取当前请求所需的数据，组合为现有 `AgentContext`。Prompt Formatter 继续负责格式化，AgentController 继续保持通用执行边界。

# Alternatives

1. **继续由 ConversationOrchestrator 装配全部上下文。** 拒绝。Orchestrator 会同时承担业务流程、Provider 调用、状态语义和数据组合，违反单一职责并提高变更风险。
2. **让 AgentController 直接调用各 Domain Provider。** 拒绝。通用 Agent 执行层将依赖具体业务 Domain，难以复用和测试。
3. **创建第二套 AgentContext 或新的 Context Domain。** 拒绝。本决策是职责拆分，不是 Schema 重构；重复 Context 会产生转换和一致性问题。
4. **让 ContextAssembler 直接访问 Repository。** 拒绝。Assembler 只负责聚合，数据读取语义仍属于 Resolver/Provider。

# Consequences

- Runtime Builder 负责组装并注入 `ContextAssembler`；生产入口必须使用统一 Composition Root。
- ConversationOrchestrator 负责请求流程，ContextAssembler 负责装配，Prompt Formatter 负责呈现，职责边界更清晰。
- Memory、Relationship、Emotion 等 Domain 仍通过 Provider 暴露读取能力，Assembler 不保存或提交状态。
- 现有 `AgentContext` 与 Prompt 格式保持不变，迁移需要双路径一致性回归测试。
- 旧 fallback 暂时保留会形成有限技术债；确认所有生产构建路径均完成注入后，才能另行决策其移除时间。
