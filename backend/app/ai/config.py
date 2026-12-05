"""
LLM API 配置模块
单平台架构：智谱 GLM（文本 glm-4.5-air + 视觉 glm-4v-flash，共用同一 key）
独立存放所有 API 配置，避免硬编码；所有配置 env 优先。

字段名沿用 API_KEY / BASE_URL / MODEL / VISION_* 不改，只把读取来源
换成 ZHIPU_* 环境变量，避免改动所有调用方（langchain_client.py 等）。
"""
import os
from dataclasses import dataclass


@dataclass
class LLMConfig:
    """LLM 配置类（文本 / 视觉 / 图像生成）"""

    # ── 文本链路（智谱 GLM：对话 / suggestions / RAG / tool calling） ──
    API_KEY: str = ""  # 从环境变量 ZHIPU_API_KEY 读取，禁止硬编码
    BASE_URL: str = "https://open.bigmodel.cn/api/paas/v4"
    MODEL: str = "glm-4.5-air"

    # ── 视觉链路（智谱 GLM：图片理解） ──
    VISION_API_KEY: str = ""  # 默认与文本链路同 key，ZHIPU_VISION_* 可单独覆盖
    VISION_BASE_URL: str = "https://open.bigmodel.cn/api/paas/v4"
    VISION_MODEL: str = "glm-4v-flash"

    # ── 图像生成（空字符串 = 走本地 SVG 头像降级） ──
    IMAGE_MODEL: str = ""

    # ── 采样参数（两条链路共用） ──
    TEMPERATURE: float = 0.7
    MAX_TOKENS: int = 1024
    TOP_P: float = 0.9

    # ── RAG 知识库服务（8002） ──
    RAG_SERVICE_URL: str = "http://localhost:8002"
    # 20s：8002 dense-only 冷启动首次检索实测 11.7~16.4s（embedding 首次连智谱），
    # 暖态 0.2~0.9s。此处原为 3s，导致聊天链路大部分检索超时后静默回落本地兜底，
    # 模型根本拿不到规则——这是「召回触发不稳定」的真实主因之一（2026-12-03 实测）。
    RAG_TIMEOUT: int = 20  # 秒
    # 单次检索召回块数。默认 8：E-2 实测原话与 Agent 改写变体最远排到第 8 名，
    # topK=4 会漏掉 08-preferences（实测原话与改写变体最远排到第 8 名）。
    RAG_TOP_K: int = 8
    # 强约束注入：不再依赖模型「自己决定调用 search_knowledge」。
    # 每轮对话前用用户问题预检索一次，把规则作为硬性约束拼进 system prompt。
    # 关闭后退回纯工具模式（模型自主决定是否检索）。
    RAG_PREFETCH_ENABLED: bool = True
    # 预检索块数：比工具模式略小，避免每轮塞满上下文；规则类文档小节已在
    # 切片阶段合并，6 块足以覆盖「基调 + 规则 + 禁止项 + 场景话术」。
    RAG_PREFETCH_TOP_K: int = 6
    # 注入正文上限（字符）。超出按召回顺序截断，并在末尾标注还有多少条。
    RAG_PREFETCH_MAX_CHARS: int = 2500
    # 预检索结果的进程内缓存秒数（同一问题重复提问时省掉一次 embedding）。
    RAG_PREFETCH_CACHE_TTL: int = 300
    # 服务间共享密钥：与 8002 的 SERVICE_TOKEN 同值，随 /retrieve 以
    # X-Service-Token 头发送。留空则不发送（8002 侧也未配置时不校验）。
    SERVICE_TOKEN: str = ""

    def __post_init__(self):
        """兜底：未显式传值时，从环境变量补齐关键配置。

        这样 LLMConfig() 与 LLMConfig.from_env() 行为一致，
        避免调用方忘记传值导致 API_KEY 为空。
        """
        import os as _os
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except Exception:
            pass

        if not self.API_KEY or not str(self.API_KEY).strip():
            self.API_KEY = _os.getenv("ZHIPU_API_KEY", "").strip()
        # GLM 的文本与视觉共用同一个 key；未单独配置视觉 key 时沿用它
        if not self.VISION_API_KEY or not str(self.VISION_API_KEY).strip():
            self.VISION_API_KEY = _os.getenv("ZHIPU_VISION_API_KEY", "").strip() or self.API_KEY
        if _os.getenv("ZHIPU_BASE_URL"):
            self.BASE_URL = _os.getenv("ZHIPU_BASE_URL").strip()
            self.VISION_BASE_URL = self.BASE_URL
        if _os.getenv("ZHIPU_MODEL"):
            self.MODEL = _os.getenv("ZHIPU_MODEL").strip()
        if _os.getenv("ZHIPU_VISION_BASE_URL"):
            self.VISION_BASE_URL = _os.getenv("ZHIPU_VISION_BASE_URL").strip()
        if _os.getenv("ZHIPU_VISION_MODEL"):
            self.VISION_MODEL = _os.getenv("ZHIPU_VISION_MODEL").strip()
        if "ZHIPU_IMAGE_MODEL" in _os.environ:
            self.IMAGE_MODEL = _os.getenv("ZHIPU_IMAGE_MODEL", "").strip()
        if _os.getenv("LLM_TEMPERATURE"):
            self.TEMPERATURE = float(_os.getenv("LLM_TEMPERATURE"))
        if _os.getenv("LLM_MAX_TOKENS"):
            self.MAX_TOKENS = int(_os.getenv("LLM_MAX_TOKENS"))
        if _os.getenv("LLM_TOP_P"):
            self.TOP_P = float(_os.getenv("LLM_TOP_P"))
        if _os.getenv("RAG_SERVICE_URL"):
            self.RAG_SERVICE_URL = _os.getenv("RAG_SERVICE_URL").strip()
        if _os.getenv("RAG_TIMEOUT"):
            self.RAG_TIMEOUT = int(_os.getenv("RAG_TIMEOUT"))
        if _os.getenv("RAG_TOP_K"):
            # 与 8002 `/retrieve` 的 topK 约束一致（1~20）：非数字回落 8，
            # 越界（含 0/负数/大于 20）夹到 1~20，避免 422 或 ValueError 进启动链路。
            try:
                self.RAG_TOP_K = max(1, min(20, int(_os.getenv("RAG_TOP_K"))))
            except ValueError:
                self.RAG_TOP_K = 8
        if _os.getenv("RAG_PREFETCH_ENABLED"):
            self.RAG_PREFETCH_ENABLED = _os.getenv("RAG_PREFETCH_ENABLED").strip().lower() in (
                "1", "true", "yes", "on",
            )
        if _os.getenv("RAG_PREFETCH_TOP_K"):
            try:
                self.RAG_PREFETCH_TOP_K = max(1, min(20, int(_os.getenv("RAG_PREFETCH_TOP_K"))))
            except ValueError:
                self.RAG_PREFETCH_TOP_K = 6
        if _os.getenv("RAG_PREFETCH_MAX_CHARS"):
            try:
                self.RAG_PREFETCH_MAX_CHARS = max(500, int(_os.getenv("RAG_PREFETCH_MAX_CHARS")))
            except ValueError:
                self.RAG_PREFETCH_MAX_CHARS = 2500
        if _os.getenv("RAG_PREFETCH_CACHE_TTL"):
            try:
                self.RAG_PREFETCH_CACHE_TTL = max(0, int(_os.getenv("RAG_PREFETCH_CACHE_TTL")))
            except ValueError:
                self.RAG_PREFETCH_CACHE_TTL = 300
        if not str(self.SERVICE_TOKEN or "").strip():
            self.SERVICE_TOKEN = _os.getenv("SERVICE_TOKEN", "").strip()

    @classmethod
    def from_env(cls):
        """从环境变量加载配置（env-first）"""
        api_key = os.getenv("ZHIPU_API_KEY", "").strip()
        base_url = os.getenv("ZHIPU_BASE_URL", "https://open.bigmodel.cn/api/paas/v4").strip()
        return cls(
            API_KEY=api_key,
            BASE_URL=base_url,
            MODEL=os.getenv("ZHIPU_MODEL", "glm-4.5-air").strip(),
            # GLM 文本与视觉共用一个 key；ZHIPU_VISION_API_KEY 仅用于单独覆盖
            VISION_API_KEY=os.getenv("ZHIPU_VISION_API_KEY", "").strip() or api_key,
            VISION_BASE_URL=os.getenv("ZHIPU_VISION_BASE_URL", base_url).strip(),
            VISION_MODEL=os.getenv("ZHIPU_VISION_MODEL", "glm-4v-flash").strip(),
            IMAGE_MODEL=os.getenv("ZHIPU_IMAGE_MODEL", "").strip(),
            TEMPERATURE=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            MAX_TOKENS=int(os.getenv("LLM_MAX_TOKENS", "1024")),
            TOP_P=float(os.getenv("LLM_TOP_P", "0.9")),
        )

    def is_valid(self):
        """检查文本链路配置是否有效"""
        return bool(self.API_KEY and self.API_KEY.strip())

    def is_vision_valid(self):
        """检查视觉链路配置是否有效"""
        return bool(self.VISION_API_KEY and self.VISION_API_KEY.strip())

    @staticmethod
    def _mask(key: str) -> str:
        if not key:
            return ""
        if len(key) > 12:
            return key[:8] + "..." + key[-4:]
        return "****"

    def __str__(self):
        """安全打印配置（隐藏密钥）"""
        return (
            "LLMConfig(\n"
            "  文本链路 BASE_URL=" + self.BASE_URL + ", MODEL=" + self.MODEL + "\n"
            "  视觉链路 BASE_URL=" + self.VISION_BASE_URL + ", MODEL=" + self.VISION_MODEL + "\n"
            "  IMAGE_MODEL=" + (self.IMAGE_MODEL or "(空，本地 SVG 降级)") + "\n"
            "  TEMPERATURE=" + str(self.TEMPERATURE)
            + ", MAX_TOKENS=" + str(self.MAX_TOKENS)
            + ", TOP_P=" + str(self.TOP_P) + "\n"
            "  MODEL_API_KEY=" + self._mask(self.API_KEY) + "\n"
            "  VISION_API_KEY=" + self._mask(self.VISION_API_KEY) + "\n"
            ")"
        )


_llm_config = None


def get_llm_config():
    """获取 LLM 配置（单例模式）"""
    global _llm_config
    if _llm_config is None:
        _llm_config = LLMConfig.from_env()
    return _llm_config


def reload_config():
    """重新加载配置"""
    global _llm_config
    _llm_config = None
    return get_llm_config()
