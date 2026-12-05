"""记忆服务模块 - 处理用户记忆和心情数据的CRUD操作。

SQLAlchemy failures intentionally propagate: infrastructure failure is not an
empty user result and the HTTP layer maps it to 503.
"""
from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.models.memory import UserMemory, UserMood


class MemoryService:
    """记忆服务；调用方必须传入已认证的 user_id。"""

    def __init__(self, db: Session):
        self.db = db

    def search_user_memory(
        self, user_id: str, keyword: str, companion_id: Optional[str] = None
    ) -> List[UserMemory]:
        query = self.db.query(UserMemory).filter(
            UserMemory.user_id == user_id,
            UserMemory.keyword.ilike(f"%{keyword}%"),
        )
        if companion_id is not None:
            query = query.filter(UserMemory.companion_id == companion_id)
        return query.order_by(UserMemory.created_at.desc()).all()

    def add_user_memory(
        self,
        user_id: str,
        memory_type: str,
        keyword: str,
        content: str,
        companion_id: Optional[str] = None,
    ) -> UserMemory:
        memory = UserMemory(
            user_id=user_id,
            companion_id=companion_id,
            memory_type=memory_type,
            keyword=keyword,
            content=content,
            created_at=datetime.now(),
        )
        self.db.add(memory)
        self.db.commit()
        self.db.refresh(memory)
        return memory

    def get_memory_by_id(self, memory_id: int) -> Optional[UserMemory]:
        return self.db.query(UserMemory).filter(UserMemory.id == memory_id).first()

    def update_user_memory(
        self,
        memory_id: int,
        user_id: str,
        memory_type: Optional[str] = None,
        keyword: Optional[str] = None,
        content: Optional[str] = None,
        companion_id: Optional[str] = None,
    ) -> Optional[UserMemory]:
        """Update an owned row; absent and cross-user ids both return None."""
        memory = self.get_memory_by_id(memory_id)
        if memory is None or memory.user_id != user_id:
            return None

        content_changed = content is not None and content != memory.content
        if content_changed:
            memory.content = content
            memory.keyword = keyword if keyword is not None else content[:20]
        elif keyword is not None:
            memory.keyword = keyword
        if memory_type is not None:
            memory.memory_type = memory_type
        if companion_id is not None:
            memory.companion_id = companion_id

        memory.updated_at = datetime.now()
        self.db.commit()
        self.db.refresh(memory)
        return memory

    def delete_user_memory(self, memory_id: int, user_id: str) -> bool:
        memory = self.get_memory_by_id(memory_id)
        if memory is None or memory.user_id != user_id:
            return False
        self.db.delete(memory)
        self.db.commit()
        return True

    def recent_activity(self, user_id: str, days: int) -> List[UserMemory]:
        cutoff = datetime.now() - timedelta(days=days)
        return self.db.query(UserMemory).filter(
            UserMemory.user_id == user_id,
            UserMemory.created_at >= cutoff,
        ).order_by(UserMemory.created_at.desc()).all()


class MoodService:
    """心情服务。"""

    def __init__(self, db: Session):
        self.db = db

    def get_mood_history(self, user_id: str, days: int = 7) -> List[UserMood]:
        cutoff_date = datetime.now() - timedelta(days=days)
        return self.db.query(UserMood).filter(
            UserMood.user_id == user_id,
            UserMood.created_at >= cutoff_date,
        ).order_by(UserMood.created_at.desc()).all()

    def add_user_mood(
        self, user_id: str, mood: str, score: float, note: Optional[str] = None
    ) -> UserMood:
        mood_rec = UserMood(
            user_id=user_id,
            mood=mood,
            score=score,
            note=note,
            created_at=datetime.now(),
        )
        self.db.add(mood_rec)
        self.db.commit()
        self.db.refresh(mood_rec)
        return mood_rec

    def delete_user_mood(self, mood_id: int, user_id: str) -> bool:
        """Delete by id AND authenticated owner; hide foreign ids as absent."""
        mood = self.db.query(UserMood).filter(
            UserMood.id == mood_id,
            UserMood.user_id == user_id,
        ).first()
        if mood is None:
            return False
        self.db.delete(mood)
        self.db.commit()
        return True

    def recent_activity(self, user_id: str, days: int) -> List[UserMood]:
        return self.get_mood_history(user_id, days)
