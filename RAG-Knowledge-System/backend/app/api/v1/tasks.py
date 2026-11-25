"""
任务进度查询（鉴权强制化：需 JWT + 归属校验）。
一期按 task_id 查 kb_document；二期接入 Celery 后可叠加 AsyncResult 状态。
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.response import ok
from app.core.security import require_collection_reader, require_task_owner, verify_jwt
from app.db.database import get_db
from app.models.document import KbDocument
from app.services.document_service import DocumentService

router = APIRouter()


def _task_item(doc: KbDocument) -> dict:
    """任务列表项：与单任务查询同源，额外带文档标题与更新时间。"""
    return {
        "taskId": doc.task_id,
        "documentId": doc.id,
        "documentTitle": doc.title,
        "status": doc.status,
        "progress": doc.progress,
        "errorMsg": doc.error_msg,
        "chunkCount": doc.chunk_count,
        "updatedAt": doc.updated_at.isoformat() if doc.updated_at else None,
    }


@router.get("/tasks", dependencies=[Depends(verify_jwt)])
async def list_tasks(
    collectionId: str = Query(..., min_length=1, description="知识库 ID"),
    status: Optional[str] = Query(None, description="按文档状态过滤"),
    page: int = Query(1, ge=1),
    pageSize: int = Query(20, ge=1, le=100),
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """任务列表（本人或系统级只读知识库；供任务中心与刷新后恢复）。"""
    # 归属仍按知识库校验；不信任任何自称身份
    require_collection_reader(user_id, collectionId)

    docs, total = DocumentService(db).list_tasks(
        collectionId,
        status=status,
        page=page,
        page_size=pageSize,
    )
    return ok(
        {
            "items": [_task_item(doc) for doc in docs],
            "total": total,
            "page": page,
            "pageSize": pageSize,
        }
    )


@router.get("/tasks/{task_id}", dependencies=[Depends(verify_jwt)])
async def get_task_status(
    task_id: str,
    user_id: str = Depends(verify_jwt),
    db: Session = Depends(get_db),
):
    """按任务 ID 查询进度（前端轮询用；仅知识库所有者）。"""
    # 归属经 task_id → document → collection 反查，不存在与无权统一 403
    require_task_owner(user_id, task_id)

    # 与列表共用 service，避免两处按 task_id 查表的逻辑漂移
    doc = DocumentService(db).get_by_task_id(task_id)
    if doc is None:
        raise HTTPException(status_code=403, detail="无权访问该资源")

    return ok(
        {
            "taskId": task_id,
            "documentId": doc.id,
            "status": doc.status,
            "progress": doc.progress,
            "errorMsg": doc.error_msg,
            "chunkCount": doc.chunk_count,
        }
    )
