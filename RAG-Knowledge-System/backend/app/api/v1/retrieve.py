"""
检索接口。
主服务的 search_knowledge 工具与前端"检索测试"页共用本接口。
"""

import logging
import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.response import ok
from app.core.security import SYSTEM_OWNER, verify_service_token_or_jwt
from app.db.database import get_db
from app.schemas.retrieve import RetrieveRequest
from app.services.collection_service import CollectionService
from app.services.document_service import DocumentService
from app.vectorstore.store import get_vector_store

logger = logging.getLogger(__name__)
router = APIRouter()


def _expand_neighbor_context(db: Session, chunks: list, max_neighbors: int = 2) -> list:
    """把命中切片的同文档相邻切片按序并入 content，补全规则上下文。

    只对同一 document_id 内 index 相邻的切片生效；已命中的切片不重复加入。
    合并后保留原命中分数，避免改变调用方对召回相关性的判断。
    """
    if not chunks:
        return chunks

    by_doc: dict[str, list[int]] = {}
    for chunk in chunks:
        doc_id = chunk.get("documentId")
        index = chunk.get("chunkIndex")
        if doc_id and isinstance(index, int):
            by_doc.setdefault(doc_id, []).append(index)
    if not by_doc:
        return chunks

    # 一次查全相关文档的切片，避免逐条 SQL。
    from app.models.chunk import KbChunk

    rows = (
        db.query(KbChunk)
        .filter(KbChunk.document_id.in_(list(by_doc.keys())))
        .order_by(KbChunk.document_id, KbChunk.chunk_index)
        .all()
    )
    by_doc_rows: dict[str, dict[int, str]] = {}
    for row in rows:
        by_doc_rows.setdefault(row.document_id, {})[row.chunk_index] = row.content

    hit_keys = {
        (c.get("documentId"), c.get("chunkIndex")) for c in chunks
    }
    for chunk in chunks:
        doc_id = chunk.get("documentId")
        index = chunk.get("chunkIndex")
        if not doc_id or not isinstance(index, int):
            continue
        siblings = by_doc_rows.get(doc_id) or {}
        parts = []
        # 左侧（前一节规则）→ 命中本身 → 右侧（示例/禁止项）
        for offset in range(-max_neighbors, max_neighbors + 1):
            pos = index + offset
            text = siblings.get(pos)
            if not text:
                continue
            if offset == 0:
                parts.append(chunk["content"])
            elif (doc_id, pos) not in hit_keys:
                parts.append(text)
        if len(parts) > 1:
            chunk["content"] = "\n".join(parts)
            chunk["expandedChunks"] = len(parts) - 1
    return chunks


@router.post("/retrieve")
def retrieve(
    req: RetrieveRequest,
    caller_id: Optional[str] = Depends(verify_service_token_or_jwt),
    db: Session = Depends(get_db),
):
    """按角色或按知识库检索。

    路由规则：
    - 传了 collectionIds -> 直接检索这些库（校验归属与启用状态）；
    - 只传 companionId  -> 查该角色绑定的所有 active 知识库；
    - 两者都没传        -> 400。

    注意：这里必须是普通 def 而不是 async def。底层 pymilvus ``collection.search``
    是同步阻塞调用，单次检索在 CPU rerank 下可达 20~40s；若写成 async def，
    事件循环会被整段阻塞，连 ``/health`` 和登录转发都会失去响应（2026-11-21 实测）。
    普通 def 由 FastAPI 放入线程池执行，接口契约与返回结构不变。
    """
    started = time.perf_counter()
    svc = CollectionService(db)

    collections = []
    if req.collectionIds:
        for cid in req.collectionIds:
            coll = svc.get(cid)
            if coll is None:
                if caller_id is not None:
                    raise HTTPException(status_code=403, detail="无权访问该资源")
                continue
            # JWT 场景：先校验归属（只允许本人与系统库），避免通过 400 探测他人停用库
            if caller_id is not None and str(coll.created_by or "") not in (
                caller_id,
                SYSTEM_OWNER,
            ):
                raise HTTPException(status_code=403, detail="无权访问该资源")
            # 停用库显式请求 → 明确报错（不要静默跳过，否则调用方以为没有答案）
            if (coll.status or "") != "active":
                raise HTTPException(status_code=400, detail=f"知识库已停用: {cid}")
            collections.append(coll)
    elif req.companionId:
        collections = svc.list_by_companion(req.companionId)
    else:
        raise HTTPException(status_code=400, detail="必须提供 companionId 或 collectionIds")

    if not collections:
        # 尺度标记即便空结果也返回，前端不会把「无结果」误判成 dense 模式。
        store = get_vector_store()
        resolve_ms = int((time.perf_counter() - started) * 1000)
        return ok(
            {
                "chunks": [],
                "elapsedMs": resolve_ms,
                "searchedCollections": [],
                "scoreScale": getattr(store, "score_scale", "cosine"),
                "timings": {
                    "resolveMs": resolve_ms,
                    "searchMs": 0,
                    "metaMs": 0,
                    "totalMs": resolve_ms,
                },
            },
            message="没有可检索的知识库",
        )
    coll_map = {c.id: c for c in collections}
    coll_ids = list(coll_map.keys())
    resolve_done = time.perf_counter()
    resolve_ms = int((resolve_done - started) * 1000)

    top_k = req.topK or settings.retrieve_top_k
    store = get_vector_store()
    # 分数尺度随检索模式变化：dense 是 COSINE/TEI 相似度（0~1），hybrid 是 RRF 名次分
    # （实测 0.015~0.033）。两者不可共用阈值，也不可让调用方按 0~1 去解读 RRF 分数。
    score_scale = getattr(store, "score_scale", "cosine")
    if score_scale == "rrf":
        # hybrid 模式下 scoreThreshold 的 0~1 语义不成立：客户端传来的值被显式忽略，
        # 统一用 settings.hybrid_score_threshold（默认 0.0，不过滤）。
        if req.scoreThreshold is not None:
            logger.warning(
                f"hybrid 模式忽略请求 scoreThreshold={req.scoreThreshold}（RRF 尺度非 0~1）；"
                f"改用 hybrid_score_threshold={settings.hybrid_score_threshold}"
            )
        threshold = settings.hybrid_score_threshold
    else:
        threshold = (
            req.scoreThreshold
            if req.scoreThreshold is not None
            else settings.retrieve_score_threshold
        )

    # Chroma 保留原三参数接口；只有 Milvus 额外传伴侣 Partition Key。
    search_started = time.perf_counter()
    search_kwargs = {}
    if settings.vector_store_backend.lower() == "milvus":
        search_kwargs["companion_id"] = req.companionId
    pairs = store.search(coll_ids, req.query, k=top_k, **search_kwargs)
    search_done = time.perf_counter()
    search_ms = int((search_done - search_started) * 1000)

    chunks = []
    # Milvus 不在向量字段重复存标题；按命中的 document_id 从 MySQL 批量补齐（优先取 MySQL 最新标题）。
    document_ids = list({(doc.metadata or {}).get("document_id") for doc, _ in pairs})
    document_map = {
        doc.id: doc.title
        for doc in DocumentService(db).list_by_ids(document_ids)
    }
    for doc, score in pairs:
        if score < threshold:
            continue
        meta = doc.metadata or {}
        cid = meta.get("collection_id")
        coll = coll_map.get(cid)
        chunks.append(
            {
                "content": doc.page_content,
                "score": round(float(score), 4),
                "documentId": meta.get("document_id"),
                "documentTitle": document_map.get(meta.get("document_id"))
                or meta.get("document_title"),
                "collectionId": cid,
                "collectionName": coll.name if coll else None,
                "chunkIndex": meta.get("chunk_index"),
            }
        )

    # 检索侧修复（2026-12-03）：命中碎片后回补同文档相邻切片。
    # 原因：一篇《说话风格设定》被切成 24 条孤立规则，只召回「- 不要空洞鸡汤」
    # 时模型看不到它属于「禁止的说话方式」。这里把同一小节的相邻切片按序拼回，
    # 使规则、示例、禁止项一起进入上下文；不改变向量检索的召回排序。
    chunks = _expand_neighbor_context(db, chunks, max_neighbors=2)

    now = time.perf_counter()
    meta_ms = int((now - search_done) * 1000)
    elapsed_ms = int((now - started) * 1000)
    return ok(
        {
            "chunks": chunks,
            "elapsedMs": elapsed_ms,
            "searchedCollections": coll_ids,
            # 新增字段：dense=cosine/tei（0~1 相似度），hybrid=rrf（名次融合分，不可当相似度）
            "scoreScale": score_scale,
            "timings": {
                "resolveMs": resolve_ms,
                "searchMs": search_ms,
                "metaMs": meta_ms,
                "totalMs": elapsed_ms,
            },
        },
        message="检索完成",
    )
