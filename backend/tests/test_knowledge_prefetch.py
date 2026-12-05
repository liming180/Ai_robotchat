"""知识库强约束预检索（app/ai/knowledge_prefetch.py）单元测试。

覆盖 2026-12-03「小七规则不生效」三个根因中的检索侧与指令侧：
- 预检索把规则渲染成带【文档 › 小节】的硬约束块；
- 未命中时注入「未命中」提示，禁止用通用知识冒充设定；
- 服务异常/超时/未绑定伴侣一律降级为 None（不阻断对话）；
- 同一问题命中缓存，不重复请求。
"""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from app.ai import knowledge_prefetch as kp


class _Cfg(SimpleNamespace):
    RAG_SERVICE_URL = "http://127.0.0.1:8002"
    RAG_TIMEOUT = 20
    RAG_PREFETCH_ENABLED = True
    RAG_PREFETCH_TOP_K = 6
    RAG_PREFETCH_MAX_CHARS = 2500
    RAG_PREFETCH_CACHE_TTL = 300
    SERVICE_TOKEN = "svc"


@pytest.fixture(autouse=True)
def _clear():
    kp.clear_cache()
    yield
    kp.clear_cache()


def _resp(status=200, payload=None, text=""):
    resp = MagicMock()
    resp.status_code = status
    resp.json.return_value = payload or {}
    resp.text = text
    return resp


def test_prefetch_renders_rules_with_document_section_headers():
    chunks = [
        {
            "content": "- 不要空洞鸡汤\n- 不要长篇说教",
            "documentTitle": "说话风格设定",
            "chunkIndex": 3,
        },
        {
            "content": "1. 句式简短为主\n2. 情绪克制",
            "documentTitle": "说话风格设定",
            "chunkIndex": 1,
        },
    ]
    with patch("requests.post", return_value=_resp(200, {"data": {"chunks": chunks}})) as post:
        out = kp.prefetch_rules("comp-1", "你应该怎么跟我说话", _Cfg())

    assert out is not None
    assert out["chunks"] == 2
    assert "【说话风格设定】" in out["text"]
    assert "不要空洞鸡汤" in out["text"]
    assert "句式简短为主" in out["text"]
    # 请求必须带服务令牌与 companionId，topK 用预检索配置
    sent = post.call_args
    assert sent.kwargs["json"]["companionId"] == "comp-1"
    assert sent.kwargs["json"]["topK"] == 6
    assert sent.kwargs["headers"]["X-Service-Token"] == "svc"


def test_prefetch_forwards_authorization_when_present():
    with patch("requests.post", return_value=_resp(200, {"data": {"chunks": []}})) as post:
        kp.prefetch_rules("comp-1", "q", _Cfg(), authorization="Bearer abc")
    assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer abc"


def test_prefetch_returns_empty_text_when_no_chunks():
    with patch("requests.post", return_value=_resp(200, {"data": {"chunks": []}})):
        out = kp.prefetch_rules("comp-1", "今天天气怎么样", _Cfg())
    assert out is not None
    assert out["chunks"] == 0
    assert out["text"] == ""


def test_prefetch_returns_none_without_companion():
    assert kp.prefetch_rules(None, "q", _Cfg()) is None


def test_prefetch_returns_none_when_disabled():
    cfg = _Cfg(RAG_PREFETCH_ENABLED=False)
    assert kp.prefetch_rules("comp-1", "q", cfg) is None


def test_prefetch_degrades_to_none_on_connection_error():
    import requests as real_requests

    with patch("requests.post", side_effect=real_requests.ConnectionError("boom")):
        assert kp.prefetch_rules("comp-1", "q", _Cfg()) is None


def test_prefetch_degrades_to_none_on_timeout():
    import requests as real_requests

    with patch("requests.post", side_effect=real_requests.Timeout("slow")):
        assert kp.prefetch_rules("comp-1", "q", _Cfg()) is None


def test_prefetch_degrades_to_none_on_http_error():
    with patch("requests.post", return_value=_resp(403, {}, "无权访问该资源")):
        assert kp.prefetch_rules("comp-1", "q", _Cfg()) is None


def test_prefetch_caches_same_question(capsys):
    payload = {"data": {"chunks": [{"content": "规则", "documentTitle": "T"}]}}
    with patch("requests.post", return_value=_resp(200, payload)) as post:
        first = kp.prefetch_rules("comp-1", "同一问题", _Cfg())
        second = kp.prefetch_rules("comp-1", "  同一问题  ", _Cfg())  # 归一化后命中
    assert post.call_count == 1
    assert first == second
    # 缓存命中必须在日志里留痕，否则监控会把复用误判成「本轮没检索」
    out = capsys.readouterr().out
    assert "cached=1" in out


def test_prefetch_does_not_share_cache_across_companions():
    payload = {"data": {"chunks": [{"content": "规则", "documentTitle": "T"}]}}
    with patch("requests.post", return_value=_resp(200, payload)) as post:
        kp.prefetch_rules("comp-1", "q", _Cfg())
        kp.prefetch_rules("comp-2", "q", _Cfg())
    assert post.call_count == 2


def test_render_respects_char_budget_and_reports_dropped():
    chunks = [
        {"content": "A" * 200, "documentTitle": "T"},
        {"content": "B" * 200, "documentTitle": "T"},
        {"content": "C" * 200, "documentTitle": "T"},
    ]
    cfg = _Cfg(RAG_PREFETCH_MAX_CHARS=500)
    with patch("requests.post", return_value=_resp(200, {"data": {"chunks": chunks}})):
        out = kp.prefetch_rules("comp-1", "q", cfg)
    assert out["chunks"] == 2
    assert out["dropped"] == 1
    assert "另有 1 条相关规则因篇幅未展开" in out["text"]


def test_render_dedupes_repeated_neighbor_content():
    """相邻切片回补可能把同一段内容拼两次，渲染时必须去重。"""
    same = "同一段规则内容"
    chunks = [
        {"content": same, "documentTitle": "T"},
        {"content": same, "documentTitle": "T"},
    ]
    with patch("requests.post", return_value=_resp(200, {"data": {"chunks": chunks}})):
        out = kp.prefetch_rules("comp-1", "q", _Cfg())
    assert out["chunks"] == 1
    assert out["text"].count(same) == 1


# ---------- build_rules_block ----------

def test_build_rules_block_is_empty_when_prefetch_unavailable():
    assert kp.build_rules_block(None) == ""


def test_build_rules_block_marks_miss_and_forbids_impersonation():
    block = kp.build_rules_block({"text": "", "chunks": 0, "chars": 0})
    assert "未在当前伴侣的知识库中检索到" in block
    assert "不得把通用知识" in block


def test_build_rules_block_declares_hard_constraint_and_priority():
    block = kp.build_rules_block(
        {"text": "【说话风格设定】\n- 不要空洞鸡汤", "chunks": 1, "chars": 30}
    )
    assert "知识库硬性约束" in block
    assert "优先级高于你的默认" in block
    assert "不要空洞鸡汤" in block
    assert "标有「禁止」的小节" in block
    # 必须显式禁止「再查一次」：否则模型重复调用空结果的工具后会改口说没找到
    assert "已足够回答" in block
    assert "不要为了「确认一下」" in block