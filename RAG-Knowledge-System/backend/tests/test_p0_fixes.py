"""P0 缺陷修复防回归测试（B2+B5、B11、B4）。

使用 FastAPI TestClient 与内存桩对象验证接口契约，不依赖真实 MySQL / Milvus 在线。
"""

import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import jwt
import pytest
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings  # noqa: E402
from app.core.security import verify_service_token_or_jwt  # noqa: E402
from app.db.database import get_db  # noqa: E402
from main import app  # noqa: E402


def _make_jwt(user_id: str, secret: str = "test-hs512-secret-" + "x" * 48) -> str:
    now = int(time.time())
    return jwt.encode(
        {"userId": user_id, "iat": now, "exp": now + 3600},
        secret,
        algorithm="HS512",
    )


def _fake_coll(
    cid: str,
    created_by: str | None,
    status: str = "active",
    companion_id: str = "comp-1",
    name: str = "测试库",
):
    return SimpleNamespace(
        id=cid,
        name=name,
        description=None,
        companion_id=companion_id,
        status=status,
        created_by=created_by,
        deleted=0,
        to_dict=lambda: {
            "id": cid,
            "name": name,
            "companionId": companion_id,
            "status": status,
            "createdBy": created_by,
        },
    )


class FakeVectorStore:
    score_scale = "cosine"

    def search(self, coll_ids, query, k=8, **kwargs):
        return []


# ------------------------------------------------------------------
# B2 + B5: /retrieve 双通道鉴权 + 归属/状态校验
# ------------------------------------------------------------------
def test_verify_service_token_or_jwt_precedence(monkeypatch):
    secret = "test-hs512-secret-" + "x" * 48
    monkeypatch.setattr(settings, "jwt_secret_key", secret)
    monkeypatch.setattr(settings, "service_token", "svc-secret")

    token_a = _make_jwt("user-a", secret)
    # 1) 两头都在（管理台）→ JWT 优先，返回 userId
    assert (
        verify_service_token_or_jwt(
            x_service_token="svc-secret",
            authorization=f"Bearer {token_a}",
        )
        == "user-a"
    )
    # 2) 仅 X-Service-Token（5000）→ 返回 None
    assert (
        verify_service_token_or_jwt(
            x_service_token="svc-secret",
            authorization=None,
        )
        is None
    )
    # 3) 两头都缺且配置了 SERVICE_TOKEN → 401
    with pytest.raises(Exception) as exc_info:
        verify_service_token_or_jwt(x_service_token=None, authorization=None)
    assert getattr(exc_info.value, "status_code", None) == 401


def test_retrieve_collection_ids_auth_and_status(monkeypatch):
    secret = "test-hs512-secret-" + "x" * 48
    monkeypatch.setattr(settings, "jwt_secret_key", secret)
    monkeypatch.setattr(settings, "service_token", "svc-secret")

    colls = {
        "coll-a": _fake_coll("coll-a", created_by="user-a", status="active"),
        "coll-a-disabled": _fake_coll("coll-a-disabled", created_by="user-a", status="disabled"),
        "coll-b": _fake_coll("coll-b", created_by="user-b", status="active"),
        "coll-b-disabled": _fake_coll("coll-b-disabled", created_by="user-b", status="disabled"),
        "coll-sys": _fake_coll("coll-sys", created_by="system", status="active"),
    }

    fake_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with (
            patch("app.api.v1.retrieve.CollectionService") as mock_coll_svc_cls,
            patch("app.api.v1.retrieve.get_vector_store", return_value=FakeVectorStore()),
            patch("app.api.v1.retrieve.DocumentService") as mock_doc_svc_cls,
        ):
            mock_coll_svc = mock_coll_svc_cls.return_value
            mock_coll_svc.get.side_effect = lambda cid: colls.get(cid)
            mock_doc_svc_cls.return_value.list_by_ids.return_value = []

            client = TestClient(app)
            jwt_a = _make_jwt("user-a", secret)
            both_headers = {
                "Authorization": f"Bearer {jwt_a}",
                "X-Service-Token": "svc-secret",
            }
            svc_headers = {"X-Service-Token": "svc-secret"}

            # 1) JWT 用户查他人私有库 → 403
            r = client.post(
                "/api/v1/kb/retrieve",
                headers=both_headers,
                json={"collectionIds": ["coll-b"], "query": "hi", "topK": 3},
            )
            assert r.status_code == 403

            # 2) JWT 用户查不存在库 → 403（防探测）
            r = client.post(
                "/api/v1/kb/retrieve",
                headers=both_headers,
                json={"collectionIds": ["not-exist"], "query": "hi", "topK": 3},
            )
            assert r.status_code == 403

            # 3) JWT 用户查他人已停用库 → 403（先判归属，不泄露停用状态）
            r = client.post(
                "/api/v1/kb/retrieve",
                headers=both_headers,
                json={"collectionIds": ["coll-b-disabled"], "query": "hi", "topK": 3},
            )
            assert r.status_code == 403

            # 4) JWT 用户查自己停用库 → 400
            r = client.post(
                "/api/v1/kb/retrieve",
                headers=both_headers,
                json={"collectionIds": ["coll-a-disabled"], "query": "hi", "topK": 3},
            )
            assert r.status_code == 400
            assert "知识库已停用" in r.json()["message"]

            # 5) JWT 用户查自己 active 库 → 200
            r = client.post(
                "/api/v1/kb/retrieve",
                headers=both_headers,
                json={"collectionIds": ["coll-a"], "query": "hi", "topK": 3},
            )
            assert r.status_code == 200
            assert r.json()["data"]["searchedCollections"] == ["coll-a"]

            # 6) JWT 用户查 system 库 → 200
            r = client.post(
                "/api/v1/kb/retrieve",
                headers=both_headers,
                json={"collectionIds": ["coll-sys"], "query": "hi", "topK": 3},
            )
            assert r.status_code == 200
            assert r.json()["data"]["searchedCollections"] == ["coll-sys"]

            # 7) 仅 X-Service-Token（5000）查 active 库 → 200
            r = client.post(
                "/api/v1/kb/retrieve",
                headers=svc_headers,
                json={"collectionIds": ["coll-b"], "query": "hi", "topK": 3},
            )
            assert r.status_code == 200
            assert r.json()["data"]["searchedCollections"] == ["coll-b"]

            # 8) 仅 X-Service-Token（5000）查停用库 → 400
            r = client.post(
                "/api/v1/kb/retrieve",
                headers=svc_headers,
                json={"collectionIds": ["coll-b-disabled"], "query": "hi", "topK": 3},
            )
            assert r.status_code == 400
    finally:
        app.dependency_overrides.clear()


# ------------------------------------------------------------------
# B11: 建库 companionId 必填 + 改库不允许置空
# ------------------------------------------------------------------
def test_collection_companion_id_required_and_non_blank(monkeypatch):
    secret = "test-hs512-secret-" + "x" * 48
    monkeypatch.setattr(settings, "jwt_secret_key", secret)

    fake_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        client = TestClient(app)
        jwt_a = _make_jwt("user-a", secret)
        headers = {"Authorization": f"Bearer {jwt_a}"}

        # 缺 companionId → 422
        r = client.post("/api/v1/kb/collections", headers=headers, json={"name": "test"})
        assert r.status_code == 422

        # 空串 → 422
        r = client.post(
            "/api/v1/kb/collections",
            headers=headers,
            json={"name": "test", "companionId": ""},
        )
        assert r.status_code == 422

        # 纯空白 → 422
        r = client.post(
            "/api/v1/kb/collections",
            headers=headers,
            json={"name": "test", "companionId": "   "},
        )
        assert r.status_code == 422

        # PUT 置空 → 400（且不触发 require_companion_owner）
        owned = _fake_coll("coll-a", created_by="user-a")
        with (
            patch("app.api.v1.collections.require_collection_owner", return_value=owned),
            patch("app.api.v1.collections.require_companion_owner") as mock_comp_owner,
            patch("app.api.v1.collections.CollectionService") as mock_svc_cls,
        ):
            mock_svc = mock_svc_cls.return_value
            mock_svc.get.return_value = owned
            mock_svc.update.return_value = owned

            r = client.put(
                "/api/v1/kb/collections/coll-a",
                headers=headers,
                json={"companionId": ""},
            )
            assert r.status_code == 400
            assert "companionId 不能置空" in r.json()["message"]
            mock_comp_owner.assert_not_called()

            # PUT 仅改名称（不传 companionId）→ 200
            r = client.put(
                "/api/v1/kb/collections/coll-a",
                headers=headers,
                json={"name": "新名字"},
            )
            assert r.status_code == 200
    finally:
        app.dependency_overrides.clear()


# ------------------------------------------------------------------
# B4: 批量上传两阶段原子校验（任一非法则整批 400，零落盘/入库/入队）
# ------------------------------------------------------------------
def test_upload_documents_atomic_two_phase(monkeypatch):
    secret = "test-hs512-secret-" + "x" * 48
    monkeypatch.setattr(settings, "jwt_secret_key", secret)

    owned = _fake_coll("coll-a", created_by="user-a")
    fake_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: fake_db
    try:
        with (
            patch("app.api.v1.documents.require_collection_owner", return_value=owned),
            patch("app.api.v1.documents.CollectionService") as mock_coll_svc_cls,
            patch("app.api.v1.documents.DocumentService") as mock_doc_svc_cls,
            patch("app.api.v1.documents.submit_ingest", return_value="task-1") as mock_ingest,
        ):
            mock_coll_svc = mock_coll_svc_cls.return_value
            mock_coll_svc.get.return_value = owned
            mock_doc_svc = mock_doc_svc_cls.return_value

            client = TestClient(app)
            headers = {"Authorization": f"Bearer {_make_jwt('user-a', secret)}"}

            # 1) 含一个非法后缀 bad.pdf → 整批 400，零副作用
            r = client.post(
                "/api/v1/kb/collections/coll-a/documents/upload",
                headers=headers,
                files=[
                    ("files", ("good1.md", b"# hello", "text/markdown")),
                    ("files", ("good2.txt", b"world", "text/plain")),
                    ("files", ("bad.pdf", b"%PDF-1.4", "application/pdf")),
                ],
            )
            assert r.status_code == 400
            body = r.json()
            assert body["success"] is False
            rejected = body["error"]["details"]["rejected"]
            assert len(rejected) == 1
            assert rejected[0]["fileName"] == "bad.pdf"
            mock_doc_svc.save_upload.assert_not_called()
            mock_doc_svc.create_file_doc.assert_not_called()
            mock_ingest.assert_not_called()
            mock_coll_svc.refresh_counts.assert_not_called()

            # 2) 含空文件 → 整批 400，零副作用
            r = client.post(
                "/api/v1/kb/collections/coll-a/documents/upload",
                headers=headers,
                files=[
                    ("files", ("good1.md", b"# hello", "text/markdown")),
                    ("files", ("empty.txt", b"", "text/plain")),
                ],
            )
            assert r.status_code == 400
            assert r.json()["error"]["details"]["rejected"][0]["fileName"] == "empty.txt"
            mock_doc_svc.save_upload.assert_not_called()

            # 3) 全合法 → 200，落盘 + 建库 + 入队 + 刷新计数
            mock_doc_svc.save_upload.side_effect = ["/tmp/1.md", "/tmp/2.txt"]
            mock_doc_svc.create_file_doc.side_effect = [
                SimpleNamespace(id="d1", title="good1"),
                SimpleNamespace(id="d2", title="good2"),
            ]
            r = client.post(
                "/api/v1/kb/collections/coll-a/documents/upload",
                headers=headers,
                files=[
                    ("files", ("good1.md", b"# hello", "text/markdown")),
                    ("files", ("good2.txt", b"world", "text/plain")),
                ],
            )
            assert r.status_code == 200
            assert len(r.json()["data"]) == 2
            assert mock_doc_svc.save_upload.call_count == 2
            assert mock_doc_svc.create_file_doc.call_count == 2
            assert mock_ingest.call_count == 2
            mock_coll_svc.refresh_counts.assert_called_once_with("coll-a")
    finally:
        app.dependency_overrides.clear()
