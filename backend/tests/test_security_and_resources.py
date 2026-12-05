"""Security and ownership contract tests; no paid LLM calls."""
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main
from app.config import settings
from app.core.security import _DEBUG_SECRET, verify_secret_alignment
from app.models.memory import UserMemory, UserMood
from app.services.memory_service import MemoryService, MoodService


@pytest.fixture(autouse=True)
def force_debug_secret(monkeypatch):
    """Tests always use the documented debug key, regardless of the developer shell."""
    monkeypatch.setattr(settings, "app_debug", True)
    monkeypatch.setattr(settings, "jwt_secret_key", _DEBUG_SECRET)


@pytest.fixture
def isolated_db(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    UserMemory.__table__.create(engine)
    UserMood.__table__.create(engine)
    Session = sessionmaker(bind=engine)
    monkeypatch.setattr("app.database.SessionLocal", Session)
    monkeypatch.setattr(main, "_sync_memory_vector_on_create", lambda *args, **kwargs: None)
    monkeypatch.setattr(main, "_sync_memory_vector_on_update", lambda *args, **kwargs: None)
    monkeypatch.setattr(main, "_sync_memory_vector_on_delete", lambda *args, **kwargs: None)
    return Session


def _token(user_id, secret=_DEBUG_SECRET, include_exp=True, algorithm="HS512"):
    claims = {"userId": user_id}
    if include_exp:
        claims["exp"] = datetime.now(timezone.utc) + timedelta(minutes=5)
    return jwt.encode(claims, secret, algorithm=algorithm)


def _auth(user_id):
    return {"Authorization": f"Bearer {_token(user_id)}"}


def test_jwt_requires_hs512_exp_and_user_id(isolated_db):
    with TestClient(main.app) as client:
        assert client.get("/api/v1/memory").status_code == 401
        assert client.get("/api/v1/memory", headers=_auth("u1")).status_code == 200
        assert client.get(
            "/api/v1/memory",
            headers={"Authorization": f"Bearer {_token('u1', include_exp=False)}"},
        ).status_code == 401
        assert client.get(
            "/api/v1/memory",
            headers={"Authorization": f"Bearer {_token('u1', algorithm='HS256')}"},
        ).status_code == 401
        missing_user = jwt.encode(
            {"exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
            _DEBUG_SECRET,
            algorithm="HS512",
        )
        assert client.get(
            "/api/v1/mood", headers={"Authorization": f"Bearer {missing_user}"}
        ).status_code == 401


def test_production_requires_secret_and_debug_allows_chat_only(monkeypatch, caplog):
    monkeypatch.setattr(settings, "app_debug", False)
    monkeypatch.setattr(settings, "jwt_secret_key", "")
    with pytest.raises(RuntimeError):
        verify_secret_alignment()
    monkeypatch.setattr(settings, "app_debug", True)
    assert len(verify_secret_alignment()) == 8
    assert "仅聊天" in caplog.text


def test_memory_companion_filter_and_cross_user_isolation(isolated_db):
    with TestClient(main.app) as client:
        first = client.post(
            "/api/v1/memory",
            headers=_auth("alice"),
            json={"content": "喜欢猫", "companionId": "comp-a"},
        )
        assert first.status_code == 200, first.text
        assert first.json()["data"]["userId"] == "alice"
        assert first.json()["data"]["companionId"] == "comp-a"
        memory_id = first.json()["data"]["id"]
        client.post(
            "/api/v1/memory", headers=_auth("alice"),
            json={"content": "喜欢狗", "companionId": "comp-b"},
        )
        client.post(
            "/api/v1/memory", headers=_auth("bob"),
            json={"content": "喜欢猫", "companionId": "comp-a"},
        )
        response = client.get(
            "/api/v1/memory?companionId=comp-a", headers=_auth("alice")
        )
        assert [m["content"] for m in response.json()["data"]["memories"]] == ["喜欢猫"]
        assert client.put(
            f"/api/v1/memory/{memory_id}", headers=_auth("bob"), json={"content": "越权"}
        ).status_code == 404
        assert client.delete(
            f"/api/v1/memory/{memory_id}?userId=alice", headers=_auth("bob")
        ).status_code == 404
        assert client.delete(
            f"/api/v1/memory/{memory_id}", headers=_auth("alice")
        ).status_code == 200


def test_body_user_id_is_rejected_on_memory_and_mood(isolated_db):
    with TestClient(main.app) as client:
        assert client.post(
            "/api/v1/memory", headers=_auth("alice"),
            json={"content": "hello", "userId": "bob"},
        ).status_code == 422
        assert client.post(
            "/api/v1/mood", headers=_auth("alice"),
            json={"mood": "happy", "userId": "bob"},
        ).status_code == 422


def test_mood_delete_activities_and_validation(isolated_db):
    with TestClient(main.app) as client:
        response = client.post(
            "/api/v1/mood", headers=_auth("alice"), json={"mood": "happy", "score": 8}
        )
        assert response.status_code == 200
        mood_id = response.json()["data"]["id"]
        assert client.post(
            "/api/v1/mood", headers=_auth("alice"), json={"mood": "happy", "score": 11}
        ).status_code == 422
        assert client.post(
            "/api/v1/memory", headers=_auth("alice"), json={"content": "   "}
        ).status_code == 422
        client.post(
            "/api/v1/memory", headers=_auth("alice"), json={"content": "test activity"}
        )
        activities = client.get("/api/v1/activities?days=7&limit=10", headers=_auth("alice"))
        assert activities.status_code == 200
        assert {item["kind"] for item in activities.json()["data"]["items"]} == {"记忆", "情绪"}
        assert client.get("/api/v1/mood?days=0", headers=_auth("alice")).status_code == 422
        assert client.get("/api/v1/activities?limit=0", headers=_auth("alice")).status_code == 422
        assert client.delete(f"/api/v1/mood/{mood_id}", headers=_auth("bob")).status_code == 404
        assert client.delete(f"/api/v1/mood/{mood_id}", headers=_auth("alice")).status_code == 200
        assert client.delete(f"/api/v1/mood/{mood_id}", headers=_auth("alice")).status_code == 404


def test_suggestions_requires_jwt():
    with TestClient(main.app) as client:
        assert client.post("/api/v1/ai/suggestions", json={"messages": []}).status_code == 401
        assert client.post(
            "/api/v1/ai/suggestions", json={"messages": []}, headers=_auth("alice")
        ).status_code == 200


def test_old_user_id_get_routes_are_gone():
    paths = {(route.path, method) for route in main.app.routes for method in getattr(route, "methods", set())}
    assert ("GET", "/api/v1/memory/{user_id}") not in {(m, p) for p, m in paths}
    assert ("GET", "/api/v1/mood/{user_id}") not in {(m, p) for p, m in paths}


def test_memory_service_sql_error_propagates():
    class BrokenQuery:
        def filter(self, *args):
            raise RuntimeError("simulated SQL outage")

    class BrokenDb:
        def query(self, model):
            return BrokenQuery()

    with pytest.raises(RuntimeError, match="simulated SQL outage"):
        MemoryService(BrokenDb()).search_user_memory("alice", "")
