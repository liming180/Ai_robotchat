"""知识库强约束预检索（2026-12-03）。

背景（小七《说话风格设定》实测）：
    工具模式下，规则要不要生效取决于模型「这一轮是否决定调用
    search_knowledge」。同一句「你应该怎么跟我说话」可能查、也可能不查；
    而 5000 的 RAG_TIMEOUT 原为 3s，8002 冷启动单次检索实测 11.7~16.4s，
    绝大多数调用直接超时回落，模型看到的是「知识库中没有找到相关内容」，
    于是用通用人设作答。表现为「知识库没有约束力」。

本模块把检索从「模型可选动作」改成「服务端每轮必做的确定性步骤」：
    1. 每轮对话前用用户问题预检索当前伴侣知识库（topK 由配置控制）；
    2. 命中结果按【文档 › 小节】渲染成硬性约束块，拼进 system prompt；
    3. 检索失败/无命中都不阻断对话，只在 prompt 里明确写「未命中」，
       让模型不得用通用知识冒充伴侣设定。

设计约束：
    - 只读：不写任何库、不改向量，幂等；
    - 不抛异常：任何失败都降级为 None，让上层退回工具模式；
    - 有缓存：同一伴侣 + 同一问题在 TTL 内复用结果，避免重复 embedding；
    - 不信任客户端身份：companion_id 由调用方（5000 内部）传入，
      8002 侧仍按 JWT/服务令牌校验归属。
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# (companion_id, normalized_query) -> (expires_at, rendered_or_None)
_CACHE: Dict[Tuple[str, str], Tuple[float, Optional[Dict[str, Any]]]] = {}
_CACHE_LOCK = threading.Lock()
_CACHE_MAX_ENTRIES = 256


def _cache_get(key: Tuple[str, str]) -> Tuple[bool, Optional[Dict[str, Any]]]:
    with _CACHE_LOCK:
        entry = _CACHE.get(key)
        if entry is None:
            return False, None
        expires_at, value = entry
        if expires_at < time.monotonic():
            _CACHE.pop(key, None)
            return False, None
        return True, value


def _cache_put(key: Tuple[str, str], value: Optional[Dict[str, Any]], ttl: int) -> None:
    if ttl <= 0:
        return
    with _CACHE_LOCK:
        if len(_CACHE) >= _CACHE_MAX_ENTRIES:
            # 简单淘汰：清掉已过期项，仍然满则整体清空。规则检索的命中率
            # 远高于重建成本，不做 LRU 精细管理，保持实现可审计。
            now = time.monotonic()
            for k in [k for k, (exp, _) in _CACHE.items() if exp < now]:
                _CACHE.pop(k, None)
            if len(_CACHE) >= _CACHE_MAX_ENTRIES:
                _CACHE.clear()
        _CACHE[key] = (time.monotonic() + ttl, value)


def clear_cache() -> None:
    """测试与运维用：清空预检索缓存。"""
    with _CACHE_LOCK:
        _CACHE.clear()


def _normalize(query: str) -> str:
    return " ".join((query or "").split()).strip().lower()


def _render(
    chunks: List[Dict[str, Any]],
    max_chars: int,
) -> Dict[str, Any]:
    """把检索结果渲染成「硬性约束」文本块。

    渲染格式强调可执行性：每条规则前面带【文档 › 小节】，让模型知道
    这条规则属于哪个主题（例如「禁止的说话方式」），而不是孤立一句话。

    标为「示例 / 参考 / 话术」的小节额外加一句「仅供语气参考，不要整句照搬」：
    否则模型会把示例句直接当作标准答案，不同问题都答同一句话
    （2026-12-03 实测：两个不同的情绪问题回复完全一致）。
    """
    lines: List[str] = []
    used = 0
    kept = 0
    dropped = 0
    seen = set()

    for chunk in chunks:
        content = (chunk.get("content") or "").strip()
        if not content:
            continue
        fingerprint = content[:120]
        if fingerprint in seen:  # 相邻切片回补可能带来重复内容
            continue
        seen.add(fingerprint)

        title = (chunk.get("documentTitle") or "").strip()
        header = f"【{title}】" if title else "【知识库规则】"
        is_example = any(
            token in title for token in ("示例", "参考", "话术", "例句")
        )
        block = f"{header}\n{content}"
        if is_example:
            block += "\n（以上仅为语气参考，不要整句照搬；请结合用户这句话换个说法。）"
        if used + len(block) > max_chars and kept > 0:
            dropped += 1
            continue
        lines.append(block)
        used += len(block)
        kept += 1

    if not lines:
        return {"text": "", "chunks": 0, "chars": 0, "dropped": 0}

    text = "\n\n".join(lines)
    if dropped:
        text += f"\n\n（另有 {dropped} 条相关规则因篇幅未展开；如需请说明具体方面再查。）"
    return {"text": text, "chunks": kept, "chars": len(text), "dropped": dropped}


def prefetch_rules(
    companion_id: Optional[str],
    query: str,
    config: Any,
    authorization: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """预检索当前伴侣的知识库，返回可直接注入 system prompt 的约束块。

    Returns:
        - ``{"text": str, "chunks": int, "chars": int, "elapsedMs": int}``
          （``chunks == 0`` 表示库存在但未命中，此时 ``text`` 为空，
          上层应注入「未命中」提示，禁止模型用通用知识冒充设定）
        - ``None`` 表示预检索不可用（未绑定伴侣 / 服务异常 / 已关闭），
          上层应退回工具模式，不要阻断对话。
    """
    if not companion_id:
        return None

    enabled = bool(getattr(config, "RAG_PREFETCH_ENABLED", True))
    if not enabled:
        return None

    query = (query or "").strip()
    if not query:
        return None

    ttl = int(getattr(config, "RAG_PREFETCH_CACHE_TTL", 300) or 0)
    key = (str(companion_id), _normalize(query))
    hit, cached = _cache_get(key)
    if hit:
        # 缓存命中也要留痕：否则监控会把「复用上次检索结果」误判成「本轮没检索」
        # （2026-12-03 工具回归实测：60 次请求只有 20 次网络检索，全是被此吞掉）。
        cached_chunks = (cached or {}).get("chunks", 0)
        print(
            f"[prefetch] companion={companion_id} chunks={cached_chunks} cached=1",
            flush=True,
        )
        return cached

    import requests

    top_k = int(getattr(config, "RAG_PREFETCH_TOP_K", 6) or 6)
    max_chars = int(getattr(config, "RAG_PREFETCH_MAX_CHARS", 2500) or 2500)
    timeout = int(getattr(config, "RAG_TIMEOUT", 20) or 20)

    headers = {"Content-Type": "application/json"}
    service_token = str(getattr(config, "SERVICE_TOKEN", "") or "").strip()
    if service_token:
        headers["X-Service-Token"] = service_token
    # 代理场景（Java 转发）下带原始 Authorization；5000 直连时通常为空，
    # 此时由 X-Service-Token 通过 8002 的服务间校验。
    if authorization:
        headers["Authorization"] = authorization

    started = time.perf_counter()
    try:
        resp = requests.post(
            config.RAG_SERVICE_URL.rstrip("/") + "/api/v1/kb/retrieve",
            json={"companionId": str(companion_id), "query": query, "topK": top_k},
            headers=headers,
            timeout=timeout,
        )
    except Exception as exc:  # 连接/超时：不阻断对话，退回工具模式
        logger.warning("[prefetch] 知识库预检索失败 companion=%s err=%s", companion_id, exc)
        _cache_put(key, None, min(ttl, 30))  # 失败短缓存，避免每轮都等满超时
        return None

    elapsed_ms = int((time.perf_counter() - started) * 1000)
    if resp.status_code >= 400:
        logger.warning(
            "[prefetch] 知识库预检索 %s companion=%s body=%s",
            resp.status_code, companion_id, resp.text[:200],
        )
        _cache_put(key, None, min(ttl, 30))
        return None

    try:
        payload = resp.json().get("data", {}) or {}
        chunks = payload.get("chunks", []) or []
    except Exception as exc:
        logger.warning("[prefetch] 检索响应解析失败 companion=%s err=%s", companion_id, exc)
        _cache_put(key, None, min(ttl, 30))
        return None

    rendered = _render(chunks, max_chars)
    rendered["elapsedMs"] = elapsed_ms
    rendered["scoreScale"] = payload.get("scoreScale")
    print(
        f"[prefetch] companion={companion_id} chunks={rendered['chunks']} "
        f"chars={rendered['chars']} elapsedMs={elapsed_ms} topK={top_k}",
        flush=True,
    )
    _cache_put(key, rendered, ttl)
    return rendered


def build_rules_block(prefetched: Optional[Dict[str, Any]]) -> str:
    """把预检索结果渲染成 system prompt 的「硬性约束」段落。

    - 命中：逐条列出，并声明优先级高于默认表达习惯；
    - 未命中：明确写「未找到」，禁止用通用知识冒充伴侣设定；
    - 不可用（None）：返回空串，交给工具模式，不干扰 prompt。
    """
    if prefetched is None:
        return ""

    text = (prefetched.get("text") or "").strip()
    if not text:
        return (
            "\n【知识库检索结果（本轮已自动检索）】\n"
            "未在当前伴侣的知识库中检索到与本轮问题直接相关的内容。\n"
            "此时不得把通用知识、其他角色或自己的想象说成是「这个伴侣的设定」；"
            "若用户问的就是伴侣设定，请直接说明知识库里没有相关设定，"
            "再以普通聊天方式回应。\n"
        )

    return (
        "\n【知识库硬性约束（本轮已自动检索，结果如下）】\n"
        "以下内容来自当前伴侣的知识库，属于必须执行的设定，优先级高于你的默认"
        "表达习惯、通用人设和示例话术：\n\n"
        + text
        + "\n\n执行要求：\n"
        # 最关键的一条：模型原会为「更保险」再调一次 search_knowledge，若那次
        # 结果为空/不完全，它就改口说「没找到」，把下面已注入的内容作废
        # （2026-12-03 工具回归实测 B-1/B-2/B-3 共 4 次）。因此必须显式禁止。
        "1. 上面就是本轮检索到的全部内容，**已足够回答**；不要为了「确认一下」\n"
        "   再去调用 search_knowledge。只有用户明确要求查阅他处/更多文档时才调用。\n"
        "2. 逐条遵守上述规则；与规则冲突的默认习惯一律让位。\n"
        "3. 禁止弱化、改写、合并或忽略任何一条禁止项（标有「禁止」的小节尤其如此）。\n"
        "4. 只把上述内容用于本轮回复的表达方式，不要原文复读整段规则，也不要逐条汇报。\n"
        "5. 上述规则未覆盖的话题，按角色设定自然聊天；不要编造知识库里没有的设定。\n"
        # 把「句式简短为主、少长段大文字」落成可核验的预算，否则模型仍会写成三段式长文。
        # 放在最末位（recency）以提高遵守率；用户明确要求罗列规则时允许突破。
        "6. 本轮表达预算：一次回复不超过 3 句、总长不超过 80 字，不分段、不加小标题，\n"
        "   不写「首先/其次/总之」这类书面结构，像微信随口聊天那样一次说一小段。\n"
        "   唯一例外：用户直接问「你被禁止/不能说什么」这类**要求列出禁止项**的问题时，\n"
        "   取消字数限制，逐条列出禁止类别（可分行），但不要展开解释、不要添加开场白。\n"
        "   注意：「你会怎么跟我说话」「你的风格是什么」属于普通问题，不算例外，\n"
        "   仍要按上面的预算用一两句话自然回答。\n"
        # 渲染块用【文档 › 小节】标注来源，模型容易连标记一起抄进回复（实测出现过
        # 整篇 1146 字带【】标题的复读）。明确禁止输出标记与原文。
        "7. 绝不输出【】标记、文档标题或小节名，也不要原文复读知识库条目；\n"
        "   把规则消化成自己的话来说。\n"
        # 知识库「正向话术示例」标注为「参考」：直接整句照搬会让不同问题得到同一个回答。
        "8. 知识库里的「示例 / 参考话术」只用来把握语气，不要整句照搬；\n"
        "   结合用户这一句的具体内容换个说法，避免不同问题回复同一句话。\n"
    )