"""LangChain tool schema, closure ownership, anonymous and migration tests."""
import sqlite3

from langchain_core.messages import HumanMessage
from types import SimpleNamespace

from app.ai.langchain_client import LangChainGLMClient
from app.ai.rag import RAGStore
from app.config import settings


def test_app_startup_applies_sqlite_schema_migration(monkeypatch):
    """TestClient startup must run migration, not just the manual init script."""
    from fastapi.testclient import TestClient
    import main

    calls = []
    monkeypatch.setattr("app.db_schema.init_schema", lambda: calls.append("migrated"))
    with TestClient(main.app):
        assert calls == ["migrated"]

from app.core.security import legacy_chat_user_id
from app.config import settings


def _client_without_llm():
    client = object.__new__(LangChainGLMClient)
    return client


def test_personal_tool_schemas_do_not_expose_identity():
    tools = _client_without_llm()._init_tools(user_id="alice", companion_id="comp-a")
    by_name = {tool.name: tool for tool in tools}
    assert set(by_name["search_user_memory"].args_schema.model_fields) == {"keyword"}
    assert set(by_name["add_user_memory"].args_schema.model_fields) == {"memory_type", "content"}
    assert set(by_name["get_mood_history"].args_schema.model_fields) == {"days"}
    for name in ("search_user_memory", "add_user_memory", "get_mood_history", "search_knowledge"):
        assert "user_id" not in by_name[name].args_schema.model_fields
        assert "companion_id" not in by_name[name].args_schema.model_fields


def test_anonymous_personal_tools_do_not_touch_database():
    tools = _client_without_llm()._init_tools()
    by_name = {tool.name: tool for tool in tools}
    assert "不可用" in by_name["search_user_memory"].invoke({"keyword": "猫"})
    assert "未保存" in by_name["add_user_memory"].invoke({"memory_type": "fact", "content": "猫"})
    assert "不可用" in by_name["get_mood_history"].invoke({"days": 7})


def test_chat_agent_receives_bound_user_and_companion():
    client = _client_without_llm()
    client.config = SimpleNamespace(MODEL="test-model", RAG_PREFETCH_ENABLED=False)
    captured = {}

    def fake_init(user_id=None, companion_id=None, knowledge_prefetched=False):
        captured["identity"] = (user_id, companion_id)
        captured["prefetched"] = knowledge_prefetched
        return []

    class FakeAgent:
        def invoke(self, payload):
            captured["messages"] = payload["messages"]
            return {"messages": []}

    client._init_tools = fake_init
    client._build_agent = lambda tools, person_section="", rules_block="": FakeAgent()
    client.agent = FakeAgent()
    client.chat("hello", user_id="alice", companion_id="comp-a")
    assert captured["identity"] == ("alice", "comp-a")
    # 预检索关闭时不得宣称已注入规则
    assert captured["prefetched"] is False
    assert all("[用户ID:" not in message.content for message in captured["messages"])


def test_chat_injects_prefetched_rules_as_hard_constraints(monkeypatch):
    """指令侧：预检索结果必须进入 system prompt，而不是只作为工具结果。"""
    client = _client_without_llm()
    client.config = SimpleNamespace(MODEL="test-model", RAG_PREFETCH_ENABLED=True)
    captured = {}

    monkeypatch.setattr(
        "app.ai.knowledge_prefetch.prefetch_rules",
        lambda companion_id, query, cfg, authorization=None: {
            "text": "【说话风格设定】\n- 不要空洞鸡汤",
            "chunks": 1,
            "chars": 24,
            "elapsedMs": 5,
        },
    )

    def fake_init(user_id=None, companion_id=None, knowledge_prefetched=False):
        captured["prefetched"] = knowledge_prefetched
        return []

    class FakeAgent:
        def invoke(self, payload):
            return {"messages": []}

    def fake_build(tools, person_section="", rules_block=""):
        captured["rules_block"] = rules_block
        return FakeAgent()

    client._init_tools = fake_init
    client._build_agent = fake_build
    client.agent = FakeAgent()
    client.chat("你应该怎么跟我说话", user_id="alice", companion_id="comp-a")

    assert captured["prefetched"] is True
    assert "知识库硬性约束" in captured["rules_block"]
    assert "不要空洞鸡汤" in captured["rules_block"]


def test_chat_skips_prefetch_without_companion(monkeypatch):
    """匿名/无伴侣会话不得发起预检索，也不得注入约束块。"""
    client = _client_without_llm()
    client.config = SimpleNamespace(MODEL="test-model", RAG_PREFETCH_ENABLED=True)
    called = []
    captured = {}

    def spy(*args, **kwargs):
        called.append(args)
        return None

    monkeypatch.setattr("app.ai.knowledge_prefetch.prefetch_rules", spy)

    class FakeAgent:
        def invoke(self, payload):
            return {"messages": []}

    def fake_build(tools, person_section="", rules_block=""):
        captured["rules_block"] = rules_block
        return FakeAgent()

    client._build_agent = fake_build
    client._init_tools = lambda **kwargs: []
    client.agent = FakeAgent()
    client.chat("你好", user_id="alice", companion_id=None)

    assert called == []
    assert captured["rules_block"] == ""


def test_legacy_user_id_is_debug_only(monkeypatch):
    monkeypatch.setattr(settings, "app_debug", False)
    assert legacy_chat_user_id("alice") is None
    monkeypatch.setattr(settings, "app_debug", True)
    assert legacy_chat_user_id("alice") == "alice"


def test_rag_companion_metadata_and_delete_fallback(tmp_path):
    store = RAGStore(persist_dir=str(tmp_path / "chroma"))
    store._store = None  # Explicitly exercise deterministic in-memory fallback.
    store.add_memory(
        "alice", "喜欢猫", memory_id=12, companion_id="comp-a"
    )
    assert store._memory_docs[-1].metadata["companion_id"] == "comp-a"
    # Wrong companion candidate cannot remove the row when using content fallback.
    assert store.delete_memory("alice", content="喜欢猫", companion_id="comp-b") == 0
    assert len(store._memory_docs) == 1
    assert store.delete_memory("alice", memory_id=12, companion_id="comp-a") == 1
    assert store._memory_docs == []


def test_existing_sqlite_companion_migration_is_idempotent(tmp_path, monkeypatch):
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE user_memories (id INTEGER PRIMARY KEY, user_id VARCHAR(50) NOT NULL, "
            "memory_type VARCHAR(50) NOT NULL, keyword VARCHAR(100) NOT NULL, content TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO user_memories(user_id, memory_type, keyword, content) "
            "VALUES ('alice', 'fact', '宠物', '喜欢猫')"
        )

    from sqlalchemy import create_engine, inspect
    import app.db_schema as schema

    engine = create_engine(f"sqlite:///{path.as_posix()}")
    monkeypatch.setattr(schema, "engine", engine)
    schema.init_schema()
    schema.init_schema()
    with engine.connect() as connection:
        columns = {column["name"] for column in inspect(connection).get_columns("user_memories")}
        assert "companion_id" in columns
        indexes = inspect(connection).get_indexes("user_memories")
        assert any(index["name"] == "idx_user_memory_companion" for index in indexes)
        row = connection.exec_driver_sql("SELECT companion_id FROM user_memories").one()
        assert row[0] is None
    engine.dispose()
