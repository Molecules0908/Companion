import pytest

from app.core.context.conversation_context import ConversationContext
from app.core.orchestrator.orchestrator import ConversationOrchestrator

from app.modules.memory.store import MemoryStore
from app.modules.memory.service import MemoryService
from app.modules.memory.provider import InMemoryMemoryProvider
from app.modules.memory.record import MemoryRecord

from app.plugins.llm.mock import MockLLM


class FakeOutput:
    """
    模拟输出模块
    """

    async def send(self, message: str):
        return message


@pytest.mark.anyio
async def test_full_conversation_runtime():

    # 创建 Memory 存储
    store = MemoryStore()

    # 创建 Memory 服务
    service = MemoryService(
        store
    )

    # 添加用户历史记忆
    service.remember(
        MemoryRecord(
            user_id="001",
            content="User likes AI",
            source="manual",
        )
    )

    # Memory Provider
    memory = InMemoryMemoryProvider(
        service
    )

    # 使用正式 MockLLM 插件
    llm = MockLLM()

    # 输出模块
    output = FakeOutput()


    # 创建 Orchestrator
    orchestrator = ConversationOrchestrator(
        memory=memory,
        llm=llm,
        output=output,
    )


    # 当前对话上下文
    context = ConversationContext(
        user_id="001",
        message="AI"
    )


    # 执行一次完整对话流程
    result = await orchestrator.handle(
        context
    )


    # LLM 返回结果
    assert result == "mock response"


    # 检查 Memory 是否被读取
    assert context.memories == [
        "User likes AI"
    ]
