from pathlib import Path
import sys


# ===============================
# 路径配置
# ===============================

# voice-server 根目录
VOICE_SERVER_ROOT = Path(
    "D:/Projects/Companion/voice-server"
)

# CosyVoice 源码目录
COSYVOICE_ROOT = Path(
    "D:/Projects/AI/CosyVoice"
)

# 加入 Python 搜索路径
for path in [
    VOICE_SERVER_ROOT,
    COSYVOICE_ROOT,
]:
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


# ===============================
# 导入
# ===============================

from providers.cosyvoice_provider import CosyVoiceProvider


# ===============================
# 模型
# ===============================

MODEL_DIR = Path(
    "D:/Projects/AI/Models/CosyVoice2-0.5B"
)


# ===============================
# 测试
# ===============================

def main():

    print("Loading CosyVoice2...")

    provider = CosyVoiceProvider(
        MODEL_DIR
    )

    print("Model loaded")


    text = (
        "你好，今天学习辛苦了，"
        "我会陪着你一起完成目标。"
    )


    print("Generating voice...")


    output_path = provider.generate(
        text,
        voice_id="test_voice"
    )


    print("===================")
    print("Generated:")
    print(output_path)
    print("===================")


if __name__ == "__main__":
    main()