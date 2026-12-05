"""P1 功能防回归测试（B6 / B9 / F1 / 集合统计 / 分块预览）。

覆盖范围：
- B6：文档列表 keyword / page / pageSize 与 service 层参数对齐
- B9：Milvus 分批写入的进度回调 + ingest 进度平滑公式（50 → 99 → 100）
- F1：切片级删除 / 编辑的权限链路、向量清理与 vector_id 时间戳后缀
- F5：GET /collections/stats 聚合
- F4：POST /documents/preview-chunks 纯内存分块预览

全部使用 FastAPI TestClient 与桩对象验证接口契约，不依赖真实 MySQL / Milvus 在线。
"""

import re
import sys
import time
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings  # noqa: E402
from app.db.database import get_db  # noqa: E402
from app.models.chunk import KbChunk  # noqa: E402
from app.models.collection import KbCollection  # noqa: E402
from app.models.document import KbDocument  # noqa: E402
from app.services.collection_service import CollectionService  # noqa: E402
from app.services.document_service import DocumentService  # noqa: E402
from app.vectorstore.milvus_store import MAX_INSERT_BATCH, MilvusStore  # noqa: E402
from main import app  # noqa: E402

SECRET = "test-hs512-secret-" + "x" * 48


def _make_jwt(user_id: str = "user-a") -> str:
    now = int(time.time())
    return jwt.encode(
        {"userId": user_id, "iat": now, "exp": now + 3600},
        SECRET,
        algorithm="HS512",
    )


@pytest.fixture
def auth_headers(monkeypatch):
    """固定 JWT 密钥并返回 user-a 的 Authorization 头。"""
    monkeypatch.setattr(settings, "jwt_secret_key", SECRET)
    return {"Authorization": f"Bearer {_make_jwt()}"}


# ------------------------------------------------------------------
# 桩对象
# ------------------------------------------------------------------
class _FakeQuery:
    def __init__(self, value):
        self._value = value

    def filter(self, *args, **kwargs):
        return self

    def first(self):
        return self._value


def _fake_db(chunk=None, doc=None, coll=None) -> MagicMock:
    """按 ORM 模型返回指定桩对象的会话。"""
    db = MagicMock()

    def query(model):
        if model is KbChunk:
            return _FakeQuery(chunk)
        if model is KbDocument:
            return _FakeQuery(doc)
        if model is KbCollection:
            return _FakeQuery(coll)
        return _FakeQuery(None)

    db.query.side_effect = query
    return db


class FakeVectorStore:
    """记录向量读写调用的桩。"""

    score_scale = "cosine"

    def __init__(self):
        self.deleted = []
        self.added = []

    def delete_chunks(self, collection_id, chunk_ids):
        self.deleted.append((collection_id, list(chunk_ids)))

    def add_chunks(
        self,
        collection_id,
        chunk_ids,
        texts,
        metadatas,
        on_progress=None,
    ):
        self.added.append((collection_id, list(chunk_ids), list(texts), list(metadatas)))
        if on_progress is not None:
            on_progress(len(texts), len(texts))
        return len(texts)


class FakeMilvusCollection:
    """只记录批次的 Milvus collection 替身。"""

    def __init__(self):
        self.batches = []
        self.flush_count = 0

    def insert(self, entities):
        self.batches.append(len(entities))
        if len(entities) > MAX_INSERT_BATCH:
            raise RuntimeError("单次 insert 超过 64 条")

    def flush(self):
        self.flush_count += 1


def _make_milvus_store(fake) -> MilvusStore:
    """绕过连接逻辑，直接注入假 collection。"""
    store = object.__new__(MilvusStore)
    store._collection = fake
    store._connected = True
    return store


def _clear_overrides():
    app.dependency_overrides.clear()


# ------------------------------------------------------------------
# B6：文档列表 keyword / 分页
# ------------------------------------------------------------------
def test_document_list_keyword_and_pagination(auth_headers):
    import app.api.v1.documents as documents_mod

    fake_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with (
            patch.object(documents_mod, "require_collection_reader"),
            patch.object(documents_mod, "CollectionService") as mock_coll_cls,
            patch.object(documents_mod, "DocumentService") as mock_doc_cls,
        ):
            mock_coll_cls.return_value.get.return_value = SimpleNamespace(id="coll-a")
            mock_doc_cls.return_value.list_by_collection.return_value = (
                [SimpleNamespace(to_dict=lambda: {"id": "d1"})],
                42,
            )
            client = TestClient(app)

            r = client.get(
                "/api/v1/kb/collections/coll-a/documents",
                headers=auth_headers,
                params={"keyword": "知", "page": 2, "pageSize": 5},
            )
            assert r.status_code == 200
            data = r.json()["data"]
            assert data["total"] == 42
            assert data["page"] == 2
            assert data["pageSize"] == 5
            mock_doc_cls.return_value.list_by_collection.assert_called_once_with(
                "coll-a", status=None, keyword="知", page=2, page_size=5
            )

            # pageSize=0 是「返回全量」的既有语义
            mock_doc_cls.return_value.list_by_collection.reset_mock()
            r = client.get(
                "/api/v1/kb/collections/coll-a/documents",
                headers=auth_headers,
                params={"pageSize": 0},
            )
            assert r.status_code == 200
            mock_doc_cls.return_value.list_by_collection.assert_called_once_with(
                "coll-a", status=None, keyword=None, page=1, page_size=0
            )

            # pageSize 超过上限 200 → 422
            r = client.get(
                "/api/v1/kb/collections/coll-a/documents",
                headers=auth_headers,
                params={"pageSize": 201},
            )
            assert r.status_code == 422
    finally:
        _clear_overrides()


# ------------------------------------------------------------------
# B9：进度平滑
# ------------------------------------------------------------------
def test_milvus_insert_reports_progress_per_batch():
    fake = FakeMilvusCollection()
    store = _make_milvus_store(fake)
    seen = []

    total = 130
    store.insert(
        texts=[f"文本{i}" for i in range(total)],
        companion_id="preset-2",
        collection_id="c-test",
        document_id="d-test",
        chunk_indices=list(range(total)),
        vector_ids=[f"d-test::chunk_{i}" for i in range(total)],
        on_progress=lambda done, all_count: seen.append((done, all_count)),
    )

    # 64/64/2 三个批次，每批结束回调一次
    assert fake.batches == [64, 64, 2]
    assert seen == [(64, 130), (128, 130), (130, 130)]
    assert fake.flush_count == 1


def test_ingest_progress_smoothing_formula(monkeypatch):
    """跑完整 run_ingest，验证 embedding 阶段按批次推进且不超过 99。"""
    import app.workers.ingest as ingest

    doc = SimpleNamespace(
        id="doc-1",
        deleted=0,
        title="测试文档",
        source_type="manual",
        raw_content="# 标题\n\n- 条目一\n- 条目二\n- 条目三",
        file_ext="md",
        progress=0,
        status="pending",
        error_msg=None,
        collection_id="coll-1",
        chunk_count=0,
    )
    coll = SimpleNamespace(
        id="coll-1",
        deleted=0,
        chunk_size=200,
        chunk_overlap=0,
        parser_config=None,
        companion_id="preset-2",
    )
    progress = []

    def fake_set_status(db, target, status, value, error=None):
        target.status = status
        target.progress = value
        progress.append((status, value))

    class FakeStore:
        def add_chunks(self, collection_id, chunk_ids, texts, metadatas, on_progress=None):
            total = len(texts)
            for start in range(0, total, MAX_INSERT_BATCH):
                on_progress(min(start + MAX_INSERT_BATCH, total), total)
            return total

    monkeypatch.setattr(ingest, "SessionLocal", lambda: _fake_db(doc=doc, coll=coll))
    monkeypatch.setattr(ingest, "get_vector_store", lambda: FakeStore())
    monkeypatch.setattr(ingest, "_set_status", fake_set_status)
    monkeypatch.setattr(
        "app.services.document_service.DocumentService.save_chunks",
        lambda self, document, chunks: None,
    )
    monkeypatch.setattr(
        "app.services.collection_service.CollectionService.refresh_counts",
        lambda self, collection_id: None,
    )

    ingest.run_ingest("doc-1")

    assert progress[0] == ("parsing", 10)
    assert ("chunking", 30) in progress
    assert ("embedding", 50) in progress
    # 回调发生在全部写入完成后：50 + int(49 * total / total) = 99
    assert ("embedding", 99) in progress
    assert progress[-1] == ("completed", 100)
    values = [value for _, value in progress]
    assert values == sorted(values), f"进度必须单调不减: {values}"
    assert all(0 <= value <= 100 for value in values)


# ------------------------------------------------------------------
# F1：切片删除
# ------------------------------------------------------------------
def test_delete_chunk_cleans_vector_and_counts(auth_headers):
    import app.api.v1.chunks as chunks_mod

    owner_chunk = SimpleNamespace(
        id="chunk-1",
        document_id="doc-1",
        collection_id="coll-1",
        vector_id="doc-1::chunk_0",
    )
    db_chunk = SimpleNamespace(
        id="chunk-1",
        document_id="doc-1",
        collection_id="coll-1",
        vector_id="doc-1::chunk_0",
    )
    fake_store = FakeVectorStore()
    fake_db = _fake_db(chunk=db_chunk)
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with (
            patch.object(chunks_mod, "require_chunk_owner", return_value=owner_chunk),
            patch.object(chunks_mod, "get_vector_store", return_value=fake_store),
            patch.object(chunks_mod, "DocumentService") as mock_doc_svc,
            patch.object(chunks_mod, "CollectionService") as mock_coll_svc,
        ):
            r = TestClient(app).delete(
                "/api/v1/kb/chunks/chunk-1", headers=auth_headers
            )
            assert r.status_code == 200
            assert r.json()["data"]["id"] == "chunk-1"
            assert fake_store.deleted == [("coll-1", ["doc-1::chunk_0"])]
            fake_db.delete.assert_called_once_with(db_chunk)
            mock_doc_svc.return_value.refresh_chunk_count.assert_called_once_with("doc-1")
            mock_coll_svc.return_value.refresh_counts.assert_called_once_with("coll-1")
    finally:
        _clear_overrides()


def test_delete_chunk_forbidden_when_not_owner(auth_headers):
    import app.api.v1.chunks as chunks_mod

    fake_store = FakeVectorStore()
    app.dependency_overrides[get_db] = lambda: _fake_db()
    try:
        with (
            patch.object(
                chunks_mod,
                "require_chunk_owner",
                side_effect=HTTPException(status_code=403, detail="无权访问该资源"),
            ),
            patch.object(chunks_mod, "get_vector_store", return_value=fake_store),
        ):
            r = TestClient(app).delete(
                "/api/v1/kb/chunks/chunk-x", headers=auth_headers
            )
            assert r.status_code == 403
            assert fake_store.deleted == []
    finally:
        _clear_overrides()


# ------------------------------------------------------------------
# F1：切片编辑
# ------------------------------------------------------------------
def test_update_chunk_revectorizes_with_new_vector_id(auth_headers):
    import app.api.v1.chunks as chunks_mod

    db_chunk = SimpleNamespace(
        id="chunk-1",
        document_id="doc-1",
        collection_id="coll-1",
        chunk_index=7,
        vector_id="doc-1::chunk_7",
        content="旧内容",
        char_count=3,
    )
    db_chunk.to_dict = lambda: {
        "id": db_chunk.id,
        "content": db_chunk.content,
        "vectorId": db_chunk.vector_id,
        "charCount": db_chunk.char_count,
    }
    owner_chunk = db_chunk
    doc = SimpleNamespace(id="doc-1", source_type="manual", deleted=0)
    coll = SimpleNamespace(id="coll-1", companion_id="preset-2", deleted=0)
    fake_store = FakeVectorStore()
    fake_db = _fake_db(chunk=db_chunk, doc=doc, coll=coll)
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with (
            patch.object(chunks_mod, "require_chunk_owner", return_value=owner_chunk),
            patch.object(chunks_mod, "get_vector_store", return_value=fake_store),
            patch("app.db.database.SessionLocal", lambda: fake_db),
        ):
            r = TestClient(app).put(
                "/api/v1/kb/chunks/chunk-1",
                headers=auth_headers,
                json={"content": "新内容"},
            )
            assert r.status_code == 200
            data = r.json()["data"]
            assert data["content"] == "新内容"

            # 旧向量按旧 id 删除
            assert fake_store.deleted == [("coll-1", ["doc-1::chunk_7"])]
            # 新向量带时间戳后缀，避免与 Milvus 里同 vector_id 的旧行重复命中
            assert len(fake_store.added) == 1
            coll_id, vector_ids, texts, metadatas = fake_store.added[0]
            assert coll_id == "coll-1"
            assert texts == ["新内容"]
            assert re.fullmatch(r"doc-1::chunk_7_r\d+", vector_ids[0])
            assert metadatas[0]["companion_id"] == "preset-2"
            assert metadatas[0]["document_id"] == "doc-1"

            # MySQL 记录同步更新
            assert db_chunk.content == "新内容"
            assert db_chunk.char_count == len("新内容")
            assert db_chunk.vector_id == vector_ids[0]
            fake_db.commit.assert_called()
            # 切片仍在，chunk_count 不应变化
            assert not hasattr(db_chunk, "chunk_count")
    finally:
        _clear_overrides()


def test_update_chunk_without_companion_returns_503(auth_headers):
    import app.api.v1.chunks as chunks_mod

    db_chunk = SimpleNamespace(
        id="chunk-1",
        document_id="doc-1",
        collection_id="coll-1",
        chunk_index=0,
        vector_id="doc-1::chunk_0",
        content="旧",
        char_count=1,
    )
    doc = SimpleNamespace(id="doc-1", source_type="manual", deleted=0)
    fake_store = FakeVectorStore()
    fake_db = _fake_db(chunk=db_chunk, doc=doc, coll=None)
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with (
            patch.object(chunks_mod, "require_chunk_owner", return_value=db_chunk),
            patch.object(chunks_mod, "get_vector_store", return_value=fake_store),
            patch("app.db.database.SessionLocal", lambda: fake_db),
        ):
            r = TestClient(app).put(
                "/api/v1/kb/chunks/chunk-1",
                headers=auth_headers,
                json={"content": "新内容"},
            )
            assert r.status_code == 503
            assert "companionId" in r.json()["message"]
            assert fake_store.added == []
    finally:
        _clear_overrides()


def test_chunk_routes_require_jwt():
    """未携带 JWT 时必须 401（同时锁定 chunks.router 已注册）。"""
    client = TestClient(app)
    assert client.delete("/api/v1/kb/chunks/chunk-1").status_code == 401
    assert (
        client.put("/api/v1/kb/chunks/chunk-1", json={"content": "x"}).status_code
        == 401
    )


# ------------------------------------------------------------------
# F5：集合统计
# ------------------------------------------------------------------
def test_collection_stats_service_aggregates():
    colls = [
        SimpleNamespace(status="active", document_count=6, chunk_count=338, companion_id="preset-2"),
        SimpleNamespace(status="disabled", document_count=2, chunk_count=10, companion_id="c-2"),
        SimpleNamespace(status="active", document_count=1, chunk_count=5, companion_id="preset-2"),
    ]
    db = MagicMock()
    db.query.return_value.filter.return_value.all.return_value = colls

    stats = CollectionService(db).get_stats(owner_id="user-a")

    assert stats["total"] == 3
    assert stats["active"] == 2
    assert stats["disabled"] == 1
    assert stats["documents"] == 9
    assert stats["chunks"] == 353
    assert stats["byCompanion"][0]["companionId"] == "preset-2"
    assert stats["byCompanion"][0]["collections"] == 2
    assert stats["byCompanion"][0]["documents"] == 7
    assert stats["byCompanion"][0]["chunks"] == 343


def test_collection_stats_route(auth_headers):
    import app.api.v1.collections as collections_mod

    fake_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with patch.object(collections_mod, "CollectionService") as mock_svc:
            mock_svc.return_value.get_stats.return_value = {
                "total": 1,
                "active": 1,
                "disabled": 0,
                "documents": 6,
                "chunks": 338,
                "byCompanion": [],
            }
            r = TestClient(app).get(
                "/api/v1/kb/collections/stats", headers=auth_headers
            )
            assert r.status_code == 200
            assert r.json()["data"]["chunks"] == 338
            mock_svc.return_value.get_stats.assert_called_once_with(owner_id="user-a")
    finally:
        _clear_overrides()


# ------------------------------------------------------------------
# F2：任务列表
# ------------------------------------------------------------------
def test_list_tasks_route_filters_and_paginates(auth_headers):
    import app.api.v1.tasks as tasks_mod

    doc = SimpleNamespace(
        task_id="task-1",
        id="doc-1",
        title="知识文档",
        status="completed",
        progress=100,
        error_msg=None,
        chunk_count=3,
        updated_at=datetime(2026, 11, 25, 12, 30, 0),
    )
    fake_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with (
            patch.object(tasks_mod, "require_collection_reader") as mock_reader,
            patch.object(tasks_mod, "DocumentService") as mock_svc_cls,
        ):
            mock_svc_cls.return_value.list_tasks.return_value = ([doc], 7)
            client = TestClient(app)

            r = client.get(
                "/api/v1/kb/tasks",
                headers=auth_headers,
                params={
                    "collectionId": "coll-a",
                    "status": "completed",
                    "page": 2,
                    "pageSize": 5,
                },
            )
            assert r.status_code == 200
            data = r.json()["data"]
            assert data["total"] == 7
            assert data["page"] == 2
            assert data["pageSize"] == 5
            item = data["items"][0]
            assert item["taskId"] == "task-1"
            assert item["documentId"] == "doc-1"
            assert item["documentTitle"] == "知识文档"
            assert item["status"] == "completed"
            assert item["progress"] == 100
            assert item["chunkCount"] == 3
            assert item["updatedAt"].startswith("2026-11-25T12:30:00")
            mock_reader.assert_called_once_with("user-a", "coll-a")
            mock_svc_cls.return_value.list_tasks.assert_called_once_with(
                "coll-a", status="completed", page=2, page_size=5
            )

            # 缺 collectionId → 422
            assert client.get("/api/v1/kb/tasks", headers=auth_headers).status_code == 422
            # pageSize=0 / 101 → 422
            assert (
                client.get(
                    "/api/v1/kb/tasks",
                    headers=auth_headers,
                    params={"collectionId": "coll-a", "pageSize": 0},
                ).status_code
                == 422
            )
            assert (
                client.get(
                    "/api/v1/kb/tasks",
                    headers=auth_headers,
                    params={"collectionId": "coll-a", "pageSize": 101},
                ).status_code
                == 422
            )
            # 未登录 → 401
            assert (
                client.get(
                    "/api/v1/kb/tasks", params={"collectionId": "coll-a"}
                ).status_code
                == 401
            )
    finally:
        _clear_overrides()


def test_list_tasks_forbidden_when_not_collection_reader(auth_headers):
    import app.api.v1.tasks as tasks_mod

    app.dependency_overrides[get_db] = lambda: MagicMock()
    try:
        with (
            patch.object(
                tasks_mod,
                "require_collection_reader",
                side_effect=HTTPException(status_code=403, detail="无权访问该资源"),
            ),
            patch.object(tasks_mod, "DocumentService") as mock_svc_cls,
        ):
            r = TestClient(app).get(
                "/api/v1/kb/tasks",
                headers=auth_headers,
                params={"collectionId": "coll-other"},
            )
            assert r.status_code == 403
            mock_svc_cls.return_value.list_tasks.assert_not_called()
    finally:
        _clear_overrides()


class _RecordingQuery:
    """记录 filter / offset / limit 调用的查询桩。"""

    def __init__(self, rows, count_value):
        self.rows = rows
        self.count_value = count_value
        self.filter_calls = 0
        self.offset_arg = None
        self.limit_arg = None

    def filter(self, *args, **kwargs):
        self.filter_calls += 1
        return self

    def count(self):
        return self.count_value

    def order_by(self, *args, **kwargs):
        return self

    def offset(self, value):
        self.offset_arg = value
        return self

    def limit(self, value):
        self.limit_arg = value
        return self

    def all(self):
        return self.rows


def test_list_tasks_service_applies_filters_and_paging():
    rows = [SimpleNamespace(id="doc-1")]
    q = _RecordingQuery(rows, count_value=13)
    db = MagicMock()
    db.query.return_value = q

    result, total = DocumentService(db).list_tasks(
        "coll-a", status="failed", page=3, page_size=5
    )

    assert result == rows
    assert total == 13
    # 基础过滤（collection/deleted/task_id 非空）一次 + status 一次
    assert q.filter_calls == 2
    assert q.offset_arg == 10
    assert q.limit_arg == 5

    # 不传 status 时只有基础过滤
    q2 = _RecordingQuery([], count_value=0)
    db.query.return_value = q2
    DocumentService(db).list_tasks("coll-a")
    assert q2.filter_calls == 1
    assert q2.offset_arg == 0
    assert q2.limit_arg == 20


def test_get_task_uses_shared_service(auth_headers):
    import app.api.v1.tasks as tasks_mod

    doc = SimpleNamespace(
        id="doc-1",
        status="completed",
        progress=100,
        error_msg=None,
        chunk_count=3,
    )
    app.dependency_overrides[get_db] = lambda: MagicMock()
    try:
        with (
            patch.object(tasks_mod, "require_task_owner"),
            patch.object(tasks_mod, "DocumentService") as mock_svc_cls,
        ):
            mock_svc_cls.return_value.get_by_task_id.return_value = doc
            r = TestClient(app).get(
                "/api/v1/kb/tasks/task-1", headers=auth_headers
            )
            assert r.status_code == 200
            assert r.json()["data"] == {
                "taskId": "task-1",
                "documentId": "doc-1",
                "status": "completed",
                "progress": 100,
                "errorMsg": None,
                "chunkCount": 3,
            }
            mock_svc_cls.return_value.get_by_task_id.assert_called_once_with("task-1")
    finally:
        _clear_overrides()


# ------------------------------------------------------------------
# F4：分块预览
# ------------------------------------------------------------------
def test_preview_chunks_returns_chunks_without_persistence(auth_headers):
    content = "# 标题\n\n- 条目一：说明\n- 条目二：说明\n- 条目三：说明"
    r = TestClient(app).post(
        "/api/v1/kb/documents/preview-chunks",
        headers=auth_headers,
        json={
            "content": content,
            "fileExt": "md",
            "chunkSize": 500,
            "chunkOverlap": 50,
        },
    )
    assert r.status_code == 200
    data = r.json()["data"]
    # 2026-12-03 起同一小节内的短条目会在 chunk_size 预算内贪心合并，
    # 因此 3 条短 bullet 可能并成 1 块；断言改为「不丢内容」而非「条数」。
    assert data["total"] == len(data["chunks"]) >= 1
    assert data["avgChars"] > 0
    joined = "\n".join(c["content"] for c in data["chunks"])
    for item in ("条目一", "条目二", "条目三"):
        assert item in joined
    for i, chunk in enumerate(data["chunks"]):
        assert chunk["index"] == i
        assert chunk["charCount"] == len(chunk["content"])
        assert chunk["content"].strip()


def test_preview_chunks_validation(auth_headers):
    client = TestClient(app)
    url = "/api/v1/kb/documents/preview-chunks"

    # overlap >= size
    r = client.post(
        url,
        headers=auth_headers,
        json={"content": "abc", "chunkSize": 100, "chunkOverlap": 100},
    )
    assert r.status_code == 400
    assert "chunkOverlap" in r.json()["message"]

    # 纯空白正文
    r = client.post(
        url,
        headers=auth_headers,
        json={"content": "   ", "chunkSize": 500, "chunkOverlap": 50},
    )
    assert r.status_code == 400
    assert "预览内容不能为空" in r.json()["message"]

    # 不支持的格式
    r = client.post(
        url,
        headers=auth_headers,
        json={"content": "abc", "fileExt": "pdf"},
    )
    assert r.status_code == 400
    assert "不支持的文件格式" in r.json()["message"]

    # 未登录
    assert client.post(url, json={"content": "abc"}).status_code == 401
