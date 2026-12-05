"""
LangChain 客户端 —— 智谱 GLM（glm-4.5-air）Function Calling + RAG。

工作方式：
1. chat() 把 prompt | self.llm、tools 交给 LangChain，由 LLM 决定是否调用工具。
   例如用户问"我生日是什么时候" -> 调用 search_user_memory -> 拿到结果 -> 回答。
2. 使用 LangChain 1.x 的 create_agent() 构建 Agent，工具调用循环全自动。
3. 挂载 RAG 工具 search_knowledge，支持知识库检索增强。
4. chat() / chat_stream() 均带完整异常兜底，失败由上层降级。

说明：本链路保留模型思考（thinking），换取工具选择与多步推理质量；
低延迟的普通对话走 main.py 直连链路（thinking 关闭）。
"""
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator
from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool

# LangChain 1.x 中 AgentExecutor / create_tool_calling_agent 已由 create_agent 取代
from langchain.agents import create_agent

# 联网搜索工具（可选依赖，缺失时自动跳过）
try:
    from langchain_community.tools import DuckDuckGoSearchRun
    _WEB_SEARCH_AVAILABLE = True
except Exception:
    DuckDuckGoSearchRun = None
    _WEB_SEARCH_AVAILABLE = False

from app.ai.prompts import build_system_prompt

logger = logging.getLogger(__name__)


def _search_knowledge_remote(companion_id: str, query: str, config) -> Optional[str]:
    """调 8002 RAG 服务检索知识库。

    Returns:
        - 有 chunks：拼接后的检索文本（不回落）
        - 空 chunks：提示语（正常业务结果，不回落）
        - 4xx：None，调用方收到 None 后走本地兜底
    Raises:
        超时 / 连接异常 / HTTP 5xx 时抛异常，由调用方回落本地。
    """
    import requests

    headers = {}
    service_token = str(getattr(config, "SERVICE_TOKEN", "") or "").strip()
    if service_token:
        headers["X-Service-Token"] = service_token

    top_k = int(getattr(config, "RAG_TOP_K", 8) or 8)
    # 检索侧可观测：记录是否命中、命中数与耗时，便于区分「没触发工具」与「触发但没召回」。
    import time as _time
    _started = _time.perf_counter()
    resp = requests.post(
        config.RAG_SERVICE_URL + "/api/v1/kb/retrieve",
        json={"companionId": companion_id, "query": query, "topK": top_k},
        headers=headers,
        timeout=config.RAG_TIMEOUT,
    )
    # 5xx 视为故障，抛异常触发回落
    if resp.status_code >= 500:
        raise RuntimeError("RAG 8002 返回 " + str(resp.status_code))
    # 4xx 多为请求参数问题（如 companionId 未绑定知识库），记一条 warning 后返回 None；
    # 调用方收到 None 会走本地兜底（行为与 5xx 一致，但不再抛出异常打断 Agent 链路）
    if resp.status_code >= 400:
        logger.warning("[search_knowledge] 8002 返回 %d: %s", resp.status_code, resp.text[:200])
        return None

    data = resp.json().get("data", {})
    chunks = data.get("chunks", [])
    elapsed_ms = int((_time.perf_counter() - _started) * 1000)
    print(
        f"[tool] search_knowledge remote status={resp.status_code} "
        f"chunks={len(chunks)} elapsedMs={elapsed_ms} companion={companion_id}",
        flush=True,
    )
    if not chunks:
        return "知识库中没有找到相关内容。"
    # 带来源标注，让模型知道每条规则属于哪个文档/小节，减少把碎片当完整规则。
    parts = []
    for c in chunks:
        content = (c.get("content") or "").strip()
        if not content:
            continue
        title = (c.get("documentTitle") or "").strip()
        parts.append(f"[{title}]\n{content}" if title else content)
    return "\n\n".join(parts) if parts else "知识库中没有找到相关内容。"


class NaturalLanguageOutputParser:
    """把 Agent 输出转成自然语言（去 Markdown 痕迹）"""

    @staticmethod
    def parse(text: str) -> str:
        """清理 Markdown 语法，保留纯文本"""
        if not text:
            return ""
        text = text.replace("```", "").replace("``", "")

        import re
        text = re.sub(r"<[^>]+>", "", text)

        lines = text.split("\n")
        processed_lines = []
        for line in lines:
            line = line.strip()
            if not line:
                processed_lines.append("")
                continue
            if line.startswith("#"):
                line = line.replace("#", "").strip()
            while line.startswith(("*", "?", "-", "+")):
                line = line[1:].strip()
            line = line.replace("**", "").replace("*", "").replace("_", "")
            if line:
                processed_lines.append(line)

        result = []
        for line in processed_lines:
            if line.strip() == "":
                if result and result[-1].strip() != "":
                    result.append("")
            else:
                result.append(line)

        return "\n".join(result).strip()


def create_llm():
    """创建文本链路 LLM（智谱 GLM，OpenAI 兼容协议）"""
    from app.ai.config import LLMConfig
    config = LLMConfig()

    if not config.is_valid():
        raise ValueError("LLM API 配置无效：ZHIPU_API_KEY 为空")

    return ChatOpenAI(
        model=config.MODEL,
        api_key=config.API_KEY,
        base_url=config.BASE_URL,
        temperature=config.TEMPERATURE,
        max_tokens=config.MAX_TOKENS,
        top_p=config.TOP_P,
    )


class LangChainGLMClient:
    """LangChain Agent 客户端（Function Calling + RAG）"""

    def __init__(self):
        from app.ai.config import LLMConfig
        self.config = LLMConfig()

        self.llm = create_llm()
        # 无 companionId 的默认工具集 + agent（单例，供无 companionId 场景复用）
        self.tools = self._init_tools()
        self.agent = self._build_agent(self.tools)
        print("[LangChain] Agent ready, tools: " + str([t.name for t in self.tools]))

    def _build_agent(self, tools: List[Any], person_section: str = "", rules_block: str = ""):
        """用指定工具集构建 Agent（每次调用都是纯内存操作，开销 <1ms）。

        person_section：伴侣自定义 systemPrompt。为空时输出与历史完全一致。
        rules_block：预检索到的知识库硬性约束；为空串时不改变 prompt 结构。
        """
        system_prompt = build_system_prompt(person_section=person_section)
        if rules_block:
            system_prompt = system_prompt + rules_block
        return create_agent(
            model=self.llm,
            tools=tools,
            system_prompt=system_prompt,
        )

    def _init_tools(
        self, user_id: Optional[str] = None, companion_id: Optional[str] = None,
        knowledge_prefetched: bool = False,
    ) -> List[Any]:
        """Initialize tools with server-side identity bound in closures.

        ``user_id`` and ``companion_id`` never enter an LLM tool schema. Anonymous
        calls retain chat and knowledge tools, while personal tools are no-ops.

        ``knowledge_prefetched=True`` 表示本轮规则已经由服务端预检索并注入
        system prompt；此时 ``search_knowledge`` 的语义改成「查更多细节」，
        并在描述中告知模型规则已在上下文中，避免它重复检索同一问题。
        """
        tools: List[Any] = []

        if _WEB_SEARCH_AVAILABLE:
            try:
                tools.append(
                    DuckDuckGoSearchRun(
                        name="web_search",
                        description="联网搜索工具。用户询问实时信息（新闻、天气、股价、日期相关）时使用。",
                    )
                )
            except Exception as e:
                print("[LangChain] web_search init failed: " + str(e))

        @tool
        def search_user_memory(keyword: str) -> str:
            """查询当前登录用户的记忆（数据库 + RAG 知识库双路检索）。

            当用户询问"我之前说过什么""我的偏好/生日/习惯"等与用户个人历史相关的问题时使用。

            Args:
                keyword: 检索关键词
            """
            if not user_id:
                return "当前为匿名聊天，个人记忆工具不可用。"
            print("[tool] search_user_memory keyword=" + str(keyword), flush=True)
            results: List[str] = []

            try:
                from app.database import SessionLocal
                from app.services.memory_service import MemoryService

                if SessionLocal is not None:
                    with SessionLocal() as db:
                        memories = MemoryService(db).search_user_memory(user_id, keyword, companion_id=companion_id)
                        for m in memories or []:
                            results.append(str(m.keyword) + "：" + str(m.content))
            except Exception as e:
                print("[search_user_memory] db failed: " + str(e))

            try:
                from app.ai.rag import get_rag_store
                store = get_rag_store()
                if store is not None:
                    docs = store.search(keyword, user_id=user_id, k=3)
                    for d in docs:
                        text = d.page_content.strip()
                        if text and text not in results:
                            results.append(text)
            except Exception as e:
                print("[search_user_memory] rag failed: " + str(e))

            if not results:
                return "没有找到与" + keyword + "相关的记忆。"
            return "；".join(results)

        tools.append(search_user_memory)

        @tool
        def get_mood_history(days: int = 7) -> str:
            """查询当前登录用户最近的心情历史。

            Args:
                days: 查询最近多少天，默认7天
            """
            if not user_id:
                return "当前为匿名聊天，心情历史工具不可用。"
            days = max(1, min(days, 365))
            try:
                from app.database import SessionLocal
                from app.services.memory_service import MoodService

                if SessionLocal is None:
                    return "心情数据暂不可用（数据库未配置）。"

                with SessionLocal() as db:
                    moods = MoodService(db).get_mood_history(user_id, days)
                    if not moods:
                        return "最近" + str(days) + "天没有心情记录。"
                    parts = []
                    for m in moods:
                        s = str(m.mood) + "（" + str(m.score) + "分）"
                        if m.note:
                            s += "：" + str(m.note)
                        parts.append(s)
                    return "；".join(parts)
            except Exception as e:
                print("[get_mood_history] failed: " + str(e))
                return "心情记录查询失败。"

        tools.append(get_mood_history)

        @tool
        def add_user_memory(memory_type: str, content: str) -> str:
            """保存一条当前登录用户的记忆（双写：数据库 + RAG 知识库）。

            Args:
                memory_type: 记忆类型，如 fact / preference / birthday 等
                content: 记忆内容
            """
            if not user_id:
                return "当前为匿名聊天，个人记忆工具不可用，未保存任何内容。"
            memory_type = (memory_type or "fact").strip()[:50]
            content = (content or "").strip()
            if not content:
                return "记忆内容为空，未保存。"
            keyword = content[:20]
            ok_db = False
            ok_rag = False
            memory_id = None

            try:
                from app.database import SessionLocal
                from app.services.memory_service import MemoryService

                if SessionLocal is not None:
                    with SessionLocal() as db:
                        saved = MemoryService(db).add_user_memory(
                            user_id=user_id,
                            memory_type=memory_type,
                            keyword=keyword,
                            content=content,
                            companion_id=companion_id,
                        )
                        # 先落库拿到自增 id，再把它写进向量 metadata，
                        # 后续编辑/删除记忆时才能精确反查并清理对应向量
                        memory_id = saved.id
                        ok_db = True
            except Exception as e:
                print("[add_user_memory] db failed: " + str(e))

            try:
                from app.ai.rag import get_rag_store
                store = get_rag_store()
                if store is not None:
                    store.add_memory(
                        user_id=user_id,
                        content=content,
                        memory_type=memory_type,
                        memory_id=memory_id,
                        companion_id=companion_id,
                    )
                    ok_rag = True
            except Exception as e:
                print("[add_user_memory] rag failed: " + str(e))

            if ok_db or ok_rag:
                return "记忆已保存：" + content
            return "记忆保存失败（数据库与知识库均不可用）。"

        tools.append(add_user_memory)

        @tool
        def search_knowledge(query: str) -> str:
            """检索当前伴侣 / 项目专属知识库（RAG 检索增强）。

            使用场景（必须优先使用本工具）：
            - 需要**本轮已注入规则之外**的更多细节（例如规则里只提到「有示例话术」，
              用户要求把完整示例列出来）
            - 用户询问本项目 / 团队内部的规范、约定、参数、流程、文档内容
              （如「我们的索引规范」「联合索引包含哪些列」「测试环境什么时候发布」）

            不要使用本工具的场景：
            - 说话方式、语气、禁止行为等伴侣设定：这些每轮已自动检索并写入你的
              系统提示「知识库硬性约束」，直接执行即可，不必重复查询
            - 查用户本人的记忆、聊天历史、个人偏好 → 用 search_user_memory
            - 与项目内部约定无关的纯通用常识问题（如「什么是数据库索引」）

            Args:
                query: 检索查询语句

            Returns:
                检索到的知识片段；无结果时返回"知识库中没有找到相关内容。"
            """
            # P4-4 工具选择验收：记录真实调用，避免靠答案内容猜测工具选择。
            print("[tool] search_knowledge query=" + str(query), flush=True)
            # 有 companionId 时优先调 8002 RAG 服务（远程知识库）
            if companion_id:
                try:
                    result = _search_knowledge_remote(companion_id, query, self.config)
                    if result is not None:
                        return result
                except Exception as e:
                    logger.warning("[search_knowledge] 8002 RAG 服务异常，回落本地: %s", e)
            else:
                # 无 companionId 时无法路由到伴侣知识库，明确告知而不是静默回落，
                # 避免模型以为查过库、继续用通用知识冒充伴侣设定。
                print("[tool] search_knowledge skipped: no companion_id", flush=True)
                return "当前会话未绑定伴侣知识库，无法检索该伴侣的设定。"

            # 本地 RAG 兜底（仅在有 companionId 且 8002 异常时进入）
            try:
                from app.ai.rag import get_rag_store
                store = get_rag_store()
                if store is None:
                    return "知识库暂不可用。"
                # 与远程链路用同一个召回数，避免故障切换时召回能力打折
                local_top_k = int(getattr(self.config, "RAG_TOP_K", 8) or 8)
                docs = store.search(query, k=local_top_k)
                if not docs:
                    return "知识库中没有找到相关内容。"
                return "\n".join(d.page_content.strip() for d in docs if d.page_content.strip())
            except Exception as e:
                print("[search_knowledge] local fallback failed: " + str(e))
                return "知识库检索失败。"

        tools.append(search_knowledge)

        return tools

    def _build_messages(
        self,
        user_input: str,
        chat_history: Optional[List[Dict]] = None,
        user_id: Optional[str] = None,
    ) -> List[Any]:
        """把 chat_history 转成 LangChain 消息类型"""
        messages: List[Any] = []

        for msg in (chat_history or [])[-12:]:
            role = msg.get("role", "")
            content = msg.get("content", "")
            if not content:
                continue
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role in ("assistant", "ai"):
                messages.append(AIMessage(content=content))

        text = user_input
        messages.append(HumanMessage(content=text))
        return messages

    @staticmethod
    def _extract_content(result: Any) -> str:
        """从 Agent 执行结果中提取最终回复文本"""
        if isinstance(result, dict):
            msgs = result.get("messages", [])
            for m in reversed(msgs):
                if isinstance(m, AIMessage):
                    content = m.content
                    if isinstance(content, list):
                        parts = []
                        for c in content:
                            if isinstance(c, dict) and c.get("type") == "text":
                                parts.append(c.get("text", ""))
                            elif isinstance(c, str):
                                parts.append(c)
                        content = "".join(parts)
                    if content and str(content).strip():
                        return str(content)
        return str(result)

    def chat(
        self,
        user_input: str,
        chat_history: Optional[List[Dict]] = None,
        personality: str = "温柔体贴",
        user_id: Optional[str] = None,
        companion_id: Optional[str] = None,
        system_prompt: Optional[str] = None,
        authorization: Optional[str] = None,
    ) -> Dict[str, Any]:
        """同步对话（含 Function Calling + 知识库强约束预检索）"""
        try:
            rules_block = ""
            prefetched = None
            if companion_id:
                from app.ai.knowledge_prefetch import build_rules_block, prefetch_rules
                prefetched = prefetch_rules(companion_id, user_input, self.config, authorization)
                rules_block = build_rules_block(prefetched)

            agent = self.agent
            if user_id or companion_id or system_prompt or rules_block:
                tools = self._init_tools(
                    user_id=user_id,
                    companion_id=companion_id,
                    knowledge_prefetched=prefetched is not None,
                )
                agent = self._build_agent(
                    tools, person_section=system_prompt or "", rules_block=rules_block,
                )
            messages = self._build_messages(user_input, chat_history)
            result = agent.invoke({"messages": messages})
            content = self._extract_content(result)
            return {
                "content": NaturalLanguageOutputParser.parse(content),
                "model": self.config.MODEL,
                "knowledgePrefetched": bool(prefetched and prefetched.get("chunks")),
            }
        except Exception as e:
            print("[chat] error: " + str(e))
            return {
                "content": "抱歉，我这边出了点问题：" + str(e),
                "model": self.config.MODEL,
                "knowledgePrefetched": False,
            }

    async def chat_stream(
        self,
        user_input: str,
        chat_history: Optional[List[Dict]] = None,
        personality: str = "温柔体贴",
        user_id: Optional[str] = None,
        companion_id: Optional[str] = None,
        system_prompt: Optional[str] = None,
        authorization: Optional[str] = None,
    ) -> AsyncGenerator[str, None]:
        """流式对话（含 Function Calling + 知识库强约束预检索）。

        Agent 执行完整链路后一次性拿到结果，再按块切分模拟流式输出，
        对前端表现为逐段吐字。

        有 companion_id 时：先用用户问题预检索知识库，把规则作为硬性约束
        注入 system prompt（不依赖模型自己决定是否调工具），再构建 agent。
        有 system_prompt 时把伴侣人设注入 Agent；全空时复用单例 agent。
        """
        try:
            rules_block = ""
            prefetched = None
            if companion_id:
                from app.ai.knowledge_prefetch import build_rules_block, prefetch_rules
                # 预检索是同步 HTTP，放到线程池避免阻塞事件循环（同 rag.py 的口径）
                import asyncio as _asyncio
                prefetched = await _asyncio.to_thread(
                    prefetch_rules, companion_id, user_input, self.config, authorization,
                )
                rules_block = build_rules_block(prefetched)

            agent = self.agent
            if user_id or companion_id or system_prompt or rules_block:
                tools = self._init_tools(
                    user_id=user_id,
                    companion_id=companion_id,
                    knowledge_prefetched=prefetched is not None,
                )
                agent = self._build_agent(
                    tools, person_section=system_prompt or "", rules_block=rules_block,
                )

            messages = self._build_messages(user_input, chat_history, user_id)
            result = await agent.ainvoke({"messages": messages})
            content = self._extract_content(result)
            parsed = NaturalLanguageOutputParser.parse(content)

            step = 8
            for i in range(0, len(parsed), step):
                yield parsed[i:i + step]
        except Exception as e:
            print("[chat_stream] error: " + str(e))
            yield "抱歉，我这边出了点问题：" + str(e)
