"""
切片级操作接口：单条切片编辑 / 删除（F1）。

设计约束：
- 权限链路：chunk → document → collection，collection.created_by == token.userId
- 向量操作：删旧 vector_id → 写新文本（server-side embedding）→ 更新 MySQL
- vector_id 更新：{doc_id}::chunk_{index}_r{timestamp}，区别于原始 chunk_id 防止 Milvus 冲突
- 切片内容改后 chunk_count 不变（切片仍存在，只是内容替换）
"""

import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.response import fail, ok
from app.core.security import require_chunk_owner, verify_jwt
from app.db.database import get_db
from app.models.chunk import KbChunk
from app.models.document import KbDocument
from app.schemas.document import ChunkUpdateRequest
from app.services.collection_service import CollectionService
from app.services.document_service import DocumentService
from app.vectorstore.store import get_vector_store
from fastapi.responses import JSONResponse

router = APIRouter()


# ------------------------------------------------------------------
# 切片删除
# ------------------------------------------------------------------
@router.delete("/chunks/{chunk_id}", dependencies=[Depends(verify_jwt)])
async def delete_chunk(
    chunk_id: str,
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """删除单条切片（同步清理向量；仅知识库所有者）。"""
    # 权限链路：chunk → doc → collection.created_by == user_id
    chunk = require_chunk_owner(user_id, chunk_id)

    # 删 Milvus 向量
    store = get_vector_store()
    if chunk.vector_id:
        try:
            store.delete_chunks(chunk.collection_id, [chunk.vector_id])
        except Exception as e:
            print(f"[chunks] 删除向量失败（元数据照常清理）: {e}")

    # 删 MySQL 切片记录
    db_chunk = db.query(KbChunk).filter(KbChunk.id == chunk_id).first()
    if db_chunk is not None:
        doc_id = db_chunk.document_id
        collection_id = db_chunk.collection_id
        db.delete(db_chunk)
        db.commit()

        # 回写文档 / 知识库切片计数
        DocumentService(db).refresh_chunk_count(doc_id)
        CollectionService(db).refresh_counts(collection_id)

    return ok({"id": chunk_id}, message="切片已删除")


# ------------------------------------------------------------------
# 切片编辑（内容替换 + 重新向量化）
# ------------------------------------------------------------------
@router.put("/chunks/{chunk_id}", dependencies=[Depends(verify_jwt)])
async def update_chunk(
    chunk_id: str,
    req: ChunkUpdateRequest,
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """编辑单条切片正文（触发向量替换；仅知识库所有者）。

    流程：
    1. 删除 Milvus 旧向量（按旧 vector_id）
    2. 以新内容重新写入 Milvus（server-side embedding）
    3. 更新 MySQL kb_chunk 的 content / char_count / vector_id
    """
    new_content = req.content.strip()
    if not new_content:
        return JSONResponse(
            status_code=400,
            content=fail("切片内容不能为空", code="HTTP_400"),
        )

    # 权限校验
    chunk = require_chunk_owner(user_id, chunk_id)

    # 取 collection 信息（向量化需要 companion_id）
    db_chunk = db.query(KbChunk).filter(KbChunk.id == chunk_id).first()
    if db_chunk is None:
        return JSONResponse(
            status_code=403,
            content=fail("无权访问该资源", code="HTTP_403"),
        )

    doc = (
        db.query(KbDocument)
        .filter(KbDocument.id == db_chunk.document_id, KbDocument.deleted == 0)
        .first()
    )
    if doc is None:
        return JSONResponse(
            status_code=403,
            content=fail("无权访问该资源", code="HTTP_403"),
        )

    store = get_vector_store()

    # 1. 删旧向量
    old_vector_id = db_chunk.vector_id
    if old_vector_id:
        try:
            store.delete_chunks(db_chunk.collection_id, [old_vector_id])
        except Exception as e:
            print(f"[chunks] 删除旧向量失败: {e}")

    # 2. 生成新 vector_id（加时间戳后缀，避免与 Milvus 旧记录冲突）
    new_vector_id = f"{db_chunk.document_id}::chunk_{db_chunk.chunk_index}_r{int(time.time())}"

    # 获取 companion_id（来自知识库，非切片本身）
    from app.db.database import SessionLocal

    coll_svc_db = SessionLocal() if SessionLocal is not None else db
    try:
        from app.models.collection import KbCollection

        coll = (
            coll_svc_db.query(KbCollection)
            .filter(
                KbCollection.id == db_chunk.collection_id,
                KbCollection.deleted == 0,
            )
            .first()
        )
        companion_id = coll.companion_id if coll else None
    finally:
        if coll_svc_db is not db:
            coll_svc_db.close()

    if not companion_id:
        return JSONResponse(
            status_code=503,
            content=fail("知识库缺少 companionId，无法重新向量化", code="HTTP_503"),
        )

    # 3. 写新向量
    try:
        store.add_chunks(
            db_chunk.collection_id,
            [new_vector_id],
            [new_content],
            [
                {
                    "companion_id": companion_id,
                    "document_id": db_chunk.document_id,
                    "collection_id": db_chunk.collection_id,
                    "chunk_index": db_chunk.chunk_index,
                    "source_type": doc.source_type,
                }
            ],
        )
    except Exception as e:
        return JSONResponse(
            status_code=503,
            content=fail(f"向量写入失败: {str(e)[:200]}", code="HTTP_503"),
        )

    # 4. 更新 MySQL 切片记录
    db_chunk.content = new_content
    db_chunk.char_count = len(new_content)
    db_chunk.vector_id = new_vector_id
    db.commit()
    db.refresh(db_chunk)

    return ok(db_chunk.to_dict(), message="切片已更新")
