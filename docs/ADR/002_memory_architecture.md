# ADR-002: app.memory as the Production Memory Architecture

- Status: Accepted
- Date: 2026-08-08

# Decision

`backend/app/memory`（Python 包名 `app.memory`）是唯一生产 Memory 架构，也是所有新 Memory 能力的扩展位置。

`app.core.memory` 与 `app.modules.memory` 保留为兼容层，用于承接旧 `MemoryItem`、`MemoryStore` 和规则提取接口；它们不得演化为第二套生产 Memory Domain。

# Context

`app.memory` 已包含规范的 `Memory` Entity、`MemoryRepository`、`SQLiteMemoryRepository`、`MemoryService`、`AgentMemoryProvider`、`MemoryIntelligenceService`、`MemoryPolicy`、`MemoryDecision` 和 query-aware `MemoryRetriever`。Runtime Builder 使用这套生产依赖，ContextAssembler 通过 `AgentMemoryProvider` 获取相关记忆。

项目仍保留旧 Memory 接口。当前 ChatService 的兼容写入路径仍可通过旧提取接口产生候选，再交由生产 `MemoryService` 处理。这是迁移期事实，不代表旧模型与新模型拥有同等地位。

# Alternatives

1. **长期保留两套独立生产 Memory 系统。** 拒绝。双模型、双写入和双检索会造成数据分歧、重复记忆和不可预测的 Agent Context。
2. **恢复旧 Memory 系统为主架构。** 拒绝。旧系统缺少当前生产架构已有的 Repository、Policy、Intelligence 和 query-aware Retrieval 边界。
3. **一次性删除所有兼容层。** 暂不采用。当前调用和测试仍可能依赖兼容接口，立即删除会扩大迁移风险。
4. **新建 Vector Database/RAG Memory Domain。** 拒绝。它会形成第三套 Memory 来源；向量检索应在未来作为现有 Provider/Repository 后方的可替换能力，而不是新 Domain。

# Consequences

- 新的写入策略、生命周期、检索和维护能力只能加入 `app.memory`。
- 兼容层只承担转换和旧调用适配，不直接成为 Agent Runtime 的事实来源。
- Runtime 读取必须经过 `AgentMemoryProvider`；业务层不得绕过 Repository 边界直接访问 SQLite。
- 旧提取路径需要渐进迁移到统一 Candidate/Policy 流程，并以回归测试保持行为可控。
- Memory Lifecycle 的 metadata-first 方案仍是后续设计；在实现前不得将 ACTIVE、SUPERSEDED 等状态描述为当前生产能力。
