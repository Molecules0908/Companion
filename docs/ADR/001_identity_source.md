# ADR-001: Backend CompanionProfile as Canonical Identity

- Status: Accepted
- Date: 2026-08-08

# Decision

Backend 的 `CompanionProfile` 是 Companion Identity 的唯一规范来源（Canonical Identity）。运行时身份、人格及能力引用都必须从 `CompanionProfile` 派生。

Voice Server 的 Character 配置不是身份真源。它仅服务于 Voice Server 本地的 Character API、Persona Prompt 查询和 Voice Profile 选择。Voice Server 可以通过轻量引用接收 `voice_id`，但不拥有完整 Companion Identity。

# Context

Backend 已有 `CompanionProfile`、`PersonalityProvider`、`PersonalityContextBuilder` 和 `IdentityResolver`。这些组件服务于 Agent Runtime，并承载 Companion 的身份、人格、行为规则以及可选的 Voice/Avatar 引用。旧 `PersonalityProfile` 只作为兼容 Adapter，不构成第二人格来源。

Voice Server 也有目录驱动的 Character 配置，包含名称、traits、speaking style 和 `voice_id`。这些信息目前没有进入 Backend Chat Runtime，也不存在 Character ID 与 Backend `companion_id` 之间的共享 Schema、同步协议或可靠映射。因此，Voice Server Character 无法安全地承担跨服务身份一致性责任。

# Alternatives

1. **以 Voice Server Character 作为 Canonical Identity。** 拒绝。Voice Server 的职责是 ASR、TTS、Voice Profile 和音频生成；让它拥有身份会使 Agent Runtime 依赖语音服务可用性，并把人格、记忆等认知职责带入能力服务。
2. **Backend 与 Voice Server 共同维护共享 Identity Schema。** 拒绝作为当前方案。双写会引入版本、同步、冲突解决和服务启动顺序问题，仍可能产生两个事实来源。
3. **保留两套独立身份并在运行时合并。** 拒绝。合并顺序和冲突规则会直接影响 Prompt 与行为，难以保证人格稳定。

# Consequences

- 新的身份字段和人格能力必须优先扩展 Backend `CompanionProfile`。
- Voice Server 保持可替换的语音能力边界，只拥有 Voice Profile、音频资源和模型运行配置。
- Backend 通过 `VoiceReference`、`AvatarReference` 等轻量引用连接能力命名空间，不复制模型路径、音频资源或 Avatar 资源。
- Voice Server Character 中与人格相关的字段在迁移完成前可以保留兼容用途，但不得继续演化为平行人格系统。
- 未来需要定义 ID 解析与能力发现契约；该契约不改变 Backend 对 Identity 的所有权。
