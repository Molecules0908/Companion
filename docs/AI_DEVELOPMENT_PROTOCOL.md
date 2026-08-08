# Companion AI Development Protocol

## Status and Purpose

本文档规范所有 AI Agent、Codex 和自动化开发代理在 Companion 项目中的工作流程。

它适用于：

- 新功能实现；
- Bug 修复；
- 架构设计；
- 重构与迁移；
- 测试补充；
- 文档维护；
- Backend、Voice Server、Desktop、Frontend、Avatar 和未来 Hardware 工作。

所有 AI 开发任务必须先遵守：

1. `docs/ARCHITECTURE_CONSTITUTION.md`；
2. `docs/PROJECT_CONTEXT.md`；
3. 本 Protocol；
4. 任务相关的 Domain 文档与现有测试。

当用户的明确任务要求与本 Protocol 的默认流程不同，以用户明确要求为准，但不得静默违反 Architecture Constitution。发现冲突时必须先说明并请求确认。

## 1. Task Understanding

### 1.1 No Direct Coding

AI Agent 收到任务后禁止立即编码。

在任何源码修改、脚手架创建、依赖安装或行为变更之前，必须完成任务理解和当前状态核对。

文档任务同样需要先核对当前代码与已有文档，禁止根据历史印象或未来规划虚构现状。

### 1.2 Required Task Analysis

收到任务后必须明确分析：

#### Goal

- 用户希望最终得到什么结果？
- 成功标准是什么？
- 是分析、设计、实现、诊断、验证还是迁移？
- 是否要求真实外部能力，还是仅需接口/Foundation？

#### Existing Capability

- 当前仓库已经实现了什么？
- 是否已有同名或相近 Model、Service、Provider、Builder、Policy、Repository、Port 或测试？
- 生产 Composition Root 是否已经启用该能力？
- 文档中的能力是 Current、Design Complete 还是 Future？
- 现有 API 和调用方依赖哪些兼容行为？

#### Missing Capability

- 真正缺少的是模型、策略、装配、适配器、持久化、测试还是生产接线？
- 缺口是否仅存在于 Composition Root，而不是 Domain 本身？
- 是否已有接口但缺少真实实现？
- 是否已有实现但缺少诊断、测试或文档？

#### Related Domain

- 任务属于 Identity、Memory、Relationship、Emotion、Context、Proactive、Voice、Avatar、Conversation、Desktop 或 Hardware 中的哪个 Domain？
- Canonical Source 是什么？
- 哪个 Domain 拥有状态变化？
- 是否涉及跨 Domain 协作？

### 1.3 Required Repository Inspection

开始设计前必须：

1. 读取 `PROJECT_CONTEXT.md`；
2. 读取 `ARCHITECTURE_CONSTITUTION.md`；
3. 检查目标文件和相邻模块；
4. 检查相关测试；
5. 检查 Runtime Builder / Composition Root；
6. 检查 Git branch 和 dirty worktree；
7. 区分本任务改动与用户已有改动；
8. 检查相关文档是否已经描述该能力。

不得仅凭任务描述假设文件、接口或能力存在。

### 1.4 Clarification Gate

出现以下情况必须在编码前澄清：

- 同步与异步接口冲突；
- 字段、阈值、状态或错误语义未定义；
- 任务要求与现有接口兼容性冲突；
- 需要选择 Canonical Source；
- 需要新增数据库、外部服务或破坏性迁移；
- 一个合理选择会显著改变架构或用户意图；
- 任务要求违反 Constitution。

澄清时应给出 2–3 个方案、权衡和推荐方案，不得把未决架构选择隐藏在代码中。

## 2. Architecture Impact Analysis

### 2.1 Required Pre-implementation Output

编码前必须向用户输出或在实施计划中记录：

#### Affected Domains

- 哪些 Domain 被读取？
- 哪些 Domain 被修改？
- Canonical Source 是否保持不变？
- 是否新增状态或 Candidate 生命周期？

#### Affected Modules

- 预计新增或修改哪些模块？
- 是否涉及 Model、Provider、Builder、Service、Repository、Policy、Port、API 或 Composition Root？
- 哪些已有模块明确不修改？

#### Dependencies

- 新能力依赖哪些现有接口？
- 依赖方向是否符合 Runtime → Domain → Repository？
- 是否复用现有 Provider/Service，而不是直接访问存储？
- 是否引入新的第三方依赖、模型或外部服务？

#### Boundary Risk

- 是否可能创建重复 Domain？
- 是否可能绕过 Repository/Service？
- 是否可能让 Context 成为第二数据源？
- 是否可能破坏事务提交边界？
- 是否可能破坏同步/异步兼容？
- 是否可能让 Desktop、Voice Server 或 Renderer 获得不属于它的所有权？

### 2.2 Architecture Check Template

编码前应使用以下最小格式：

```text
Goal:
Existing Capability:
Missing Capability:
Related Domain:

Affected Domains:
Affected Modules:
Dependencies:
Boundary Risk:

Recommended Design:
Compatibility Strategy:
Non-goals:
```

### 2.3 Design Approval Gate

涉及以下任一内容时，必须先完成设计并获得明确批准：

- 新 Domain；
- 新持久化状态；
- 新 Repository 或数据库 Schema；
- 新 Runtime 主路径；
- API 契约变化；
- 同步/异步语义变化；
- Identity、Memory、Relationship、Emotion、Voice 或 Avatar 所有权变化；
- 跨服务协议；
- Scheduler、Push、Hardware 或外部服务；
- Constitution Amendment。

批准前只能进行只读检查和设计，不能实施。

## 3. Implementation Rules

### 3.1 Constitution First

所有实现必须遵守 `ARCHITECTURE_CONSTITUTION.md`。

如果任务无法在 Constitution 内完成，AI Agent 必须停止实施并提出 Constitution Amendment，不得通过临时旁路规避。

### 3.2 Extend Existing Domains

必须优先扩展已有 Domain 和接口：

1. 查找现有 Model/Protocol；
2. 查找现有 Provider/Builder/Service；
3. 查找现有兼容入口；
4. 以最小 diff 扩展；
5. 保留旧调用，除非迁移已明确批准；
6. 新增实现必须从已有 Canonical Source 派生。

### 3.3 Required Boundaries

实现应使用以下边界：

- **Provider**：只读数据或外部能力访问；
- **Builder / Assembler**：构造不可变 Runtime Context；
- **Service**：业务操作和所属 Domain 的状态变化；
- **Policy**：确定性决策；
- **Repository Interface**：所属 Domain 的持久化契约；
- **Port / Adapter**：外部系统、UI、传输和设备边界；
- **Formatter / Generator**：结构化 Context 到文本或输出格式；
- **Composition Root**：依赖创建和生产装配。

### 3.4 Single Source of Truth

实现必须保持：

- Identity → `CompanionProfile`；
- Personality → `CompanionProfile` 派生 Context；
- Memory → `app.memory`；
- Relationship → Relationship Domain；
- Companion Emotion → `app.modules.emotion.EmotionState`；
- Voice capability assets → Voice Server VoiceProfile；
- Avatar runtime state → Avatar Domain；
- Context → 请求级聚合视图，不持久化。

### 3.5 Explicit Prohibitions

禁止：

- 创建重复 Domain；
- 创建平行 Identity、Memory、Personality 或 Context 系统；
- 绕过 Repository Interface 或所属 Domain Service；
- 从 Controller、Generator、Formatter、Renderer 或 Trigger Source 直接访问数据库；
- 跨层访问或反向依赖 Runtime/UI；
- 在 API、Controller、Builder 或测试替身中隐藏业务逻辑；
- 把 Prompt 当 Domain 数据源；
- 把 Request Candidate 当长期状态；
- 在 Desktop Renderer 暴露 Node API、HTTP Client、Server URL 或 `ipcRenderer`；
- 让 Voice Server 管理 Identity、Memory、Relationship、Emotion 或 Agent；
- 让 Mock 静默冒充明确选择的真实 Provider；
- 未经授权执行 commit、push、PR、破坏性 Git 或数据删除操作。

### 3.6 Business Logic Placement

业务规则必须放在可命名、可测试的 Domain Policy 或 Service 中。

禁止隐藏在：

- FastAPI route；
- Electron IPC handler；
- Vue component；
- Repository serialization；
- Prompt 字符串；
- 测试 fixture；
- `catch`/fallback 分支；
- Runtime Builder。

Composition Root 只负责装配，不负责业务决策。

### 3.7 TDD Implementation Cycle

新增功能或 Bug 修复必须按 TDD：

```text
Write failing test
    ↓
Run and confirm expected RED
    ↓
Implement minimal behavior
    ↓
Run focused GREEN
    ↓
Refactor without changing behavior
    ↓
Run regression suite
```

没有观察到预期 RED 的测试不能证明新行为。禁止先写生产代码再补测试，除非用户明确批准例外。

### 3.8 Minimal Change and Worktree Safety

- 修改范围必须与任务一致；
- 不得顺手重构无关模块；
- 必须保留用户已有未提交改动；
- 修改重叠文件前必须先读取当前内容；
- 不得使用 `git reset --hard`、破坏性 checkout 或广泛删除；
- 新依赖必须有明确必要性和批准；
- 临时输出、模型权重和大文件不得意外进入源码目录或 Git。

## 4. Testing Rules

### 4.1 Required Test Layers

新增能力必须根据风险覆盖：

#### Unit Test

验证单一 Model、Policy、Builder、Service、Provider Adapter 或纯函数：

- 正常行为；
- 边界值；
- 非法输入；
- 不可变约束；
- 确定性输出；
- 错误传播。

#### Integration Test

验证模块之间的真实契约：

- Provider → Builder；
- Service → Repository；
- Runtime Builder → Orchestrator；
- IPC → Client；
- API → Service/Provider；
- Context → Generator → Delivery。

测试可以使用 Fake/Mock 外部依赖，但生产代码必须连接真实接口，不能返回测试假数据。

#### Regression Test

验证已有能力未被破坏：

- 旧接口继续工作；
- API 请求/响应保持兼容；
- Prompt 关键输出不变化；
- Candidate 提交边界不变化；
- Tool Loop、Chat、Memory、Voice、Avatar 等相邻路径不回归；
- 旧数据库和旧配置仍可加载。

### 4.2 Failure Tests

必须覆盖适用的失败场景：

- Provider 不可用；
- Repository 写入失败；
- 网络/超时/非法响应；
- 配置缺失；
- 不合法状态转换；
- 未授权调用；
- LLM/ASR/TTS 失败；
- Candidate 不应提交；
- Delivery 不应发生。

错误语义必须符合设计：原样传播、明确包装、fail-open 或 fail-closed，不能由实现临时决定。

### 4.3 Verification Commands

任务完成前必须运行与范围匹配的验证：

```text
Focused tests
    ↓
Domain/module regression tests
    ↓
Project full test suite
    ↓
Build/type/compile check when applicable
    ↓
git diff --check
```

常见项目命令：

```bash
# Backend
cd backend
uv run pytest

# Voice Server
cd voice-server
uv run pytest

# Desktop
cd desktop
npm test -- --run
npm run build

# Frontend（任务涉及时）
cd frontend
npm test -- --run
npm run build

# Repository
git diff --check
```

必须使用项目声明的运行环境。全局 Python/Node 环境失败时，应先定位环境差异，不得随意修改项目依赖掩盖问题。

### 4.4 Evidence Before Claims

AI Agent 不得在未运行验证时声称：

- 测试通过；
- Build 成功；
- Bug 已修复；
- API 兼容；
- 没有影响其他模块；
- 任务已完成。

最终报告必须包含新鲜命令结果、通过数量、跳过项、警告和已知失败。

### 4.5 Existing Capability Protection

每次实现必须明确说明哪些已有能力经过回归验证，至少包括：

- 直接调用方；
- 同一 Domain 的旧接口；
- 相关 Runtime 主路径；
- 受影响的 API/IPC；
- 用户明确要求保持不变的模块。

如果因环境或外部依赖无法完整验证，必须如实报告，禁止推断通过。

## 5. Documentation Rules

### 5.1 Architecture-changing Tasks

涉及架构变化时，必须同步更新：

#### PROJECT_CONTEXT

更新 `docs/PROJECT_CONTEXT.md`：

- Current / Design Complete / Future 状态；
- Completed Capabilities；
- Runtime Flow；
- Domain Ownership 或 Development Stage；
- 重要文档索引。

#### ADR

创建或更新 Architecture Decision Record：

- 记录问题；
- 备选方案；
- 选择与原因；
- 影响范围；
- 兼容和迁移策略；
- 状态：Proposed / Accepted / Superseded。

若仓库尚无 ADR 目录，应在独立批准的文档任务中建立约定，不得在无关实现中随意创建格式。

#### Architecture Documentation

更新对应架构文档，例如：

- `COMPANION_ARCHITECTURE.md`；
- `IDENTITY_ARCHITECTURE.md`；
- `MEMORY_ARCHITECTURE.md`；
- `AGENT_CONTEXT_ARCHITECTURE.md`；
- `PROACTIVE_BEHAVIOR_ARCHITECTURE.md`；
- Backend/Voice/Desktop 的版本设计文档。

### 5.2 Documentation Accuracy

文档必须：

- 基于当前真实代码；
- 区分 Current、Design Complete 和 Future；
- 不把测试 Fake 描述为生产实现；
- 不把接口存在描述为 Composition Root 已启用；
- 不把设计文档描述为数据库或服务已经上线；
- 给出真实路径、真实边界和真实调用关系。

### 5.3 Documentation-only Tasks

文档任务必须：

- 只修改用户指定文档范围；
- 先读取源码和现有文档；
- 检查章节完整性、链接、LF 和尾随空白；
- 不运行无关 Build；
- 不借文档任务修改源码。

### 5.4 Constitution Changes

涉及 Canonical Source、Domain Ownership、Dependency Direction 或 Runtime Rule 的变化，必须先按 `ARCHITECTURE_CONSTITUTION.md` 的 Amendment 流程更新 Constitution，再实施代码。

## 6. Final Report Format

完成任务后必须按以下结构汇报。用户给出更具体格式时，应保留这些信息并适配用户格式。

### Implementation Summary

- 实现了什么；
- 当前行为如何变化；
- 哪些内容明确未实现；
- 是否进入生产 Runtime。

### Architecture Check

- Affected Domains；
- Canonical Source 是否保持；
- Provider/Builder/Service/Repository/Port 边界；
- Dependency Direction；
- Constitution compliance；
- 兼容策略和事务边界。

### Modified Files

- 修改文件；
- 新增文件；
- 删除文件；
- 每个文件的职责；
- 用户已有改动是否保留。

### Tests

- TDD RED 证据；
- Focused tests；
- Integration tests；
- Regression/full suite；
- Build/compile；
- `git diff --check`；
- 通过、失败、跳过和警告数量；
- 未验证内容及原因。

### Potential Risks

- 已知限制；
- 环境依赖；
- 并发、迁移、兼容或性能风险；
- 尚未生产装配的能力；
- dirty worktree 与重叠改动风险。

### Future Extension

- 下一阶段建议；
- 必须先满足的前置条件；
- Future 能力与当前实现的边界；
- 不应继续扩展的临时/兼容模块。

### Git Status

最终报告还必须包含：

- 当前 branch；
- staged / unstaged / untracked 状态；
- 是否 commit；
- 是否 push；
- 是否创建 PR。

不得执行用户未授权的 Git 操作。

## 7. Mandatory Workflow

未来 AI Agent 应按以下顺序工作：

```text
Read PROJECT_CONTEXT
    ↓
Read ARCHITECTURE_CONSTITUTION
    ↓
Understand Task
    ↓
Inspect Current Code / Tests / Git
    ↓
Architecture Impact Analysis
    ↓
Clarify and Approve Design when needed
    ↓
Write Failing Tests
    ↓
Implement Minimal Change
    ↓
Focused Verification
    ↓
Full Regression / Build
    ↓
Update Documentation / ADR when required
    ↓
git diff --check
    ↓
Final Report
```

任何阶段发现架构冲突、测试异常、用户改动重叠或权限不足时，必须停止扩张范围，先定位并报告，不得通过猜测继续。

## 8. Protocol Checklist

任务结束前，AI Agent 必须能够回答：

- [ ] 我是否准确描述了 Goal、Existing Capability、Missing Capability 和 Related Domain？
- [ ] 我是否检查了 Constitution、Project Context、源码、测试和 Git 状态？
- [ ] 我是否输出了 Affected Domains、Modules、Dependencies 和 Boundary Risk？
- [ ] 我是否保持 Single Source of Truth？
- [ ] 我是否优先扩展已有 Domain？
- [ ] 我是否使用正确的 Provider/Builder/Service/Repository/Port？
- [ ] 我是否避免隐藏业务逻辑和跨层访问？
- [ ] 我是否完成 TDD RED → GREEN？
- [ ] 我是否运行 Unit、Integration 和 Regression 验证？
- [ ] 我是否用证据确认旧能力未被破坏？
- [ ] 我是否更新了必要的 Project Context、ADR 和 Architecture Documentation？
- [ ] 我是否如实报告风险、未验证项和 Future 边界？
- [ ] 我是否保留用户已有未提交改动？
- [ ] 我是否避免未授权 commit、push 或 PR？

任何关键项无法确认时，不得宣称任务完成。
