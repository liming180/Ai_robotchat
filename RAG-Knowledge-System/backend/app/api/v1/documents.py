"""
知识文档接口：上传 / 手动录入 / 列表 / 详情 / 编辑 / 删除 / 重建索引 / 任务进度。
"""

import os
from types import SimpleNamespace
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.response import fail, ok
from app.core.security import (
    require_collection_owner,
    require_collection_reader,
    require_document_owner,
    require_document_reader,
    verify_jwt,
)
from app.db.database import get_db
from app.models.document import KbDocument
from app.parsers import get_parser
from app.schemas.document import (
    ChunkPreviewRequest,
    DocumentUpdateRequest,
    ManualDocumentCreateRequest,
)
from app.services.collection_service import CollectionService
from app.services.document_service import DocumentService
from app.vectorstore.store import get_vector_store
from app.workers.ingest import _chunk, submit_ingest

router = APIRouter()


def _require_collection(db: Session, collection_id: str):
    coll = CollectionService(db).get(collection_id)
    if coll is None:
        raise HTTPException(status_code=404, detail="知识库不存在")
    return coll


def _require_document(db: Session, doc_id: str) -> KbDocument:
    doc = DocumentService(db).get(doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在")
    return doc


# ------------------------------------------------------------------
# 上传文件
# ------------------------------------------------------------------
@router.post("/collections/{collection_id}/documents/upload", dependencies=[Depends(verify_jwt)])
async def upload_documents(
    collection_id: str,
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """上传 json / md / txt 文件，异步解析入库（仅知识库所有者）。"""
    require_collection_owner(user_id, collection_id)
    coll = _require_collection(db, collection_id)
    svc = DocumentService(db)

    allowed = settings.allowed_extensions_list
    staged: list[tuple[str, bytes]] = []
    rejected: list[dict[str, str]] = []

    # 阶段 1：纯校验（不写盘、不建库、不投递任务），避免部分文件失败留下孤儿 pending 文档
    for uf in files:
        file_name = uf.filename or "unnamed"
        ext = (os.path.splitext(file_name)[1] or "").lstrip(".").lower()

        if ext not in allowed:
            rejected.append(
                {
                    "fileName": file_name,
                    "reason": f"不支持的文件格式: {ext or '(无扩展名)'}，仅支持 {allowed}",
                }
            )
            continue

        content = await uf.read()
        if len(content) > settings.max_file_size_bytes:
            rejected.append(
                {
                    "fileName": file_name,
                    "reason": f"超过大小限制 {settings.max_file_size_mb}MB",
                }
            )
            continue
        if not content:
            rejected.append({"fileName": file_name, "reason": "内容为空"})
            continue

        staged.append((file_name, content))

    # 阶段 2：有任一非法文件则整批 400 拒绝，全部合法才落盘、建库并投递入库任务
    if rejected:
        return JSONResponse(
            status_code=400,
            content=fail(
                "存在不支持的文件，本批未写入任何文档",
                code="HTTP_400",
                details={"rejected": rejected},
            ),
        )

    results = []
    for file_name, content in staged:
        file_path = svc.save_upload(collection_id, file_name, content)
        doc = svc.create_file_doc(
            collection_id=collection_id,
            file_name=file_name,
            file_size=len(content),
            file_path=file_path,
        )
        task_id = submit_ingest(background_tasks, doc.id)
        svc.mark_task(doc, task_id)

        results.append(
            {
                "documentId": doc.id,
                "taskId": task_id,
                "title": doc.title,
                "fileName": file_name,
            }
        )

    CollectionService(db).refresh_counts(collection_id)
    return ok(results, message=f"已接收 {len(results)} 个文件，正在后台处理")


# ------------------------------------------------------------------
# 手动录入
# ------------------------------------------------------------------
@router.post("/collections/{collection_id}/documents/manual", dependencies=[Depends(verify_jwt)])
async def create_manual_document(
    collection_id: str,
    req: ManualDocumentCreateRequest,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """手动录入一条知识（仅知识库所有者）。"""
    require_collection_owner(user_id, collection_id)
    _require_collection(db, collection_id)
    svc = DocumentService(db)
    doc = svc.create_manual_doc(collection_id, req.title, req.content)
    task_id = submit_ingest(background_tasks, doc.id)
    svc.mark_task(doc, task_id)
    return ok(
        {"documentId": doc.id, "taskId": task_id, "title": doc.title},
        message="已录入，正在后台向量化",
    )


# ------------------------------------------------------------------
# 列表 / 详情 / 分块预览
# ------------------------------------------------------------------
@router.post("/documents/preview-chunks", dependencies=[Depends(verify_jwt)])
async def preview_chunks(req: ChunkPreviewRequest):
    """分块预览调参（纯内存计算，不落库、不入向量）。"""
    if req.chunkOverlap >= req.chunkSize:
        raise HTTPException(status_code=400, detail="chunkOverlap 必须小于 chunkSize")
    if not req.content.strip():
        raise HTTPException(status_code=400, detail="预览内容不能为空")

    parser = get_parser(req.fileExt)
    if parser is None:
        raise HTTPException(status_code=400, detail=f"不支持的文件格式: {req.fileExt}")

    try:
        items = parser.parse(
            req.content,
            default_title="预览文档",
            parser_config=req.parserConfig.model_dump() if req.parserConfig else None,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not items:
        return ok({"chunks": [], "total": 0, "avgChars": 0})

    fake_coll = SimpleNamespace(chunk_size=req.chunkSize, chunk_overlap=req.chunkOverlap)
    chunks = _chunk(items, fake_coll)
    total = len(chunks)
    avg_chars = round(sum(len(c["content"]) for c in chunks) / total) if total else 0
    return ok(
        {
            "chunks": [
                {
                    "index": i,
                    "title": c["title"],
                    "content": c["content"],
                    "charCount": len(c["content"]),
                }
                for i, c in enumerate(chunks)
            ],
            "total": total,
            "avgChars": avg_chars,
        }
    )


@router.get("/collections/{collection_id}/documents", dependencies=[Depends(verify_jwt)])
async def list_documents(
    collection_id: str,
    status: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    pageSize: int = Query(0, ge=0, le=200),
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """文档列表（含状态筛选、关键字搜索与分页；本人或系统级只读知识库）。"""
    require_collection_reader(user_id, collection_id)
    _require_collection(db, collection_id)
    docs, total = DocumentService(db).list_by_collection(
        collection_id,
        status=status,
        keyword=keyword,
        page=page,
        page_size=pageSize,
    )
    return ok(
        {
            "items": [d.to_dict() for d in docs],
            "total": total,
            "page": page,
            "pageSize": pageSize,
        }
    )


@router.get("/documents/{doc_id}", dependencies=[Depends(verify_jwt)])
async def get_document(
    doc_id: str,
    withChunks: bool = Query(False),
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """文档详情，可选返回切片预览（本人或系统级只读知识库）。"""
    require_document_reader(user_id, doc_id)
    doc = _require_document(db, doc_id)
    data = doc.to_dict(with_content=True)
    if withChunks:
        chunks = DocumentService(db).list_chunks(doc_id)
        data["chunks"] = [c.to_dict() for c in chunks]
    return ok(data)


# ------------------------------------------------------------------
# 编辑（所有来源支持改标题；正文编辑仅手动录入）
# ------------------------------------------------------------------
@router.put("/documents/{doc_id}", dependencies=[Depends(verify_jwt)])
async def update_document(
    doc_id: str,
    req: DocumentUpdateRequest,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """编辑文档：仅改标题时任意来源均生效且不重建向量；改正文仅限手动录入。"""
    require_document_owner(user_id, doc_id)
    doc = _require_document(db, doc_id)

    # 1) 只改标题：任何来源都允许，且不触发向量重建
    if req.content is None:
        if req.title is None:
            raise HTTPException(status_code=400, detail="没有需要更新的字段")
        doc.title = req.title.strip()
        db.commit()
        db.refresh(doc)
        return ok({"documentId": doc.id, "title": doc.title}, message="标题已更新")

    # 2) 改正文：仅手动录入
    if doc.source_type != "manual":
        raise HTTPException(
            status_code=400, detail="仅手动录入的知识支持编辑正文；文件文档请重传"
        )
    if not req.content.strip():
        raise HTTPException(status_code=400, detail="正文内容不能为空")

    svc = DocumentService(db)
    # 先清旧向量与切片
    vector_ids = svc.reset_for_reindex(doc)
    if vector_ids:
        try:
            get_vector_store().delete_chunks(doc.collection_id, vector_ids)
        except Exception as e:
            print(f"[documents] 清理旧向量失败: {e}")

    title = req.title.strip() if req.title is not None else None
    doc = svc.update_manual_doc(doc, title, req.content)
    task_id = submit_ingest(background_tasks, doc.id)
    svc.mark_task(doc, task_id)
    return ok({"documentId": doc.id, "taskId": task_id}, message="已更新，正在重新向量化")


# ------------------------------------------------------------------
# 重建索引
# ------------------------------------------------------------------
@router.post("/documents/{doc_id}/reindex", dependencies=[Depends(verify_jwt)])
async def reindex_document(
    doc_id: str,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """重新解析 + 向量化（仅知识库所有者）。"""
    require_document_owner(user_id, doc_id)
    doc = _require_document(db, doc_id)
    svc = DocumentService(db)

    vector_ids = svc.reset_for_reindex(doc)
    if vector_ids:
        try:
            get_vector_store().delete_chunks(doc.collection_id, vector_ids)
        except Exception as e:
            print(f"[documents] 清理旧向量失败: {e}")

    task_id = submit_ingest(background_tasks, doc.id)
    svc.mark_task(doc, task_id)
    return ok({"documentId": doc.id, "taskId": task_id}, message="已提交重建")


# ------------------------------------------------------------------
# 删除
# ------------------------------------------------------------------
@router.delete("/documents/{doc_id}", dependencies=[Depends(verify_jwt)])
async def delete_document(
    doc_id: str,
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """删除文档（清理切片 + 向量；仅知识库所有者）。"""
    require_document_owner(user_id, doc_id)
    doc = _require_document(db, doc_id)
    svc = DocumentService(db)
    collection_id = doc.collection_id
    file_path = doc.file_path

    vector_ids = svc.prepare_delete(doc)
    if vector_ids:
        try:
            get_vector_store().delete_chunks(collection_id, vector_ids)
        except Exception as e:
            print(f"[documents] 删除向量失败（元数据已清理）: {e}")

    DocumentService.remove_upload_file(file_path)
    CollectionService(db).refresh_counts(collection_id)
    return ok({"id": doc_id}, message="删除成功")
