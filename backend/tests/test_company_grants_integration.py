"""Exercise company grants and persisted watchlists with two local identities."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core import access
from app.core.config import settings
from app.db.session import get_db
from app.main import app
from app.models.client import Client
from app.models.company import Company
from app.models.watchlist import WatchlistItem


@pytest.fixture
def api(monkeypatch):
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    for model in (Client, Company, WatchlistItem):
        model.__table__.create(engine)
    with Session(engine) as db:
        db.add_all([Client(id=i, name=f"Client {i}") for i in (1, 2)])
        db.add_all([Company(id=i, name=f"Company {i}", client_id=1 if i < 3 else 2) for i in (1, 2, 3)])
        db.commit()

    class Database:
        def __init__(self, db):
            self.db = db
            self.add = db.add

        async def scalar(self, stmt):
            return self.db.scalar(stmt)

        async def scalars(self, stmt):
            return self.db.scalars(stmt)

        async def execute(self, stmt):
            return self.db.execute(stmt)

        async def commit(self):
            self.db.commit()

        async def refresh(self, obj):
            self.db.refresh(obj)

    async def database():
        with Session(engine) as db:
            yield Database(db)

    grants = {"alice": {"company_ids": [1, 2], "roles": ["admin"]},
              "bob": {"company_ids": [3], "roles": ["viewer"]}}
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(access, "verify_access_token", grants.__getitem__)
    app.dependency_overrides[get_db] = database
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db)
        engine.dispose()


def test_two_company_lists_and_active_company(api):
    for name, expected in (("alice", [1, 2]), ("bob", [3])):
        headers = {"Authorization": f"Bearer {name}"}
        response = api.get("/api/v1/companies", headers=headers)
        assert response.status_code == 200
        assert [company["id"] for company in response.json()] == expected
        assert api.get("/api/v1/companies/active", headers=headers).json()["id"] == expected[0]


def test_watchlist_persistence_and_role_boundary(api):
    url = "/api/v1/watchlist"
    admin = {"Authorization": "Bearer alice"}
    viewer = {"Authorization": "Bearer bob"}
    entry = {"company_id": 2, "item_type": "topic", "item_name": "Topic", "value": "local fixture"}
    created = api.post(url, json=entry, headers=admin)
    assert created.status_code == 201
    item_id = created.json()["id"]
    assert api.get(url, params={"company_id": 2}, headers=admin).json()["items"][0]["id"] == item_id
    assert api.get(url, params={"company_id": 3}, headers=viewer).json()["items"] == []
    assert api.get(url, params={"company_id": 2}, headers=viewer).status_code == 403
    assert api.post(url, json={**entry, "company_id": 3}, headers=viewer).status_code == 403
    assert api.delete(f"{url}/{item_id}", headers=viewer).status_code == 404
