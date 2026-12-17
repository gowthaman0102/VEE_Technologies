from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.core import access
from app.core.config import settings
from app.db.session import get_db
from app.main import app


@pytest.fixture
def tenant(monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(access, "verify_access_token", lambda _: {"sub":"reader", "company_ids":[7], "roles":["viewer"]})
    db = AsyncMock()
    db.scalar.return_value = 19
    async def session():
        yield db
    app.dependency_overrides[get_db] = session
    try:
        yield TestClient(app), {"Authorization":"Bearer test-transport"}, db
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_anonymous_and_unscoped_access(tenant):
    client, headers, _ = tenant
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/dashboard/overview").status_code == 401
    assert client.get("/api/v1/dashboard/overview", headers=headers).status_code == 403


def test_foreign_report_is_private(tenant):
    client, headers, db = tenant
    assert client.get("/api/v1/reports/17/download", headers=headers).status_code == 404
    assert client.delete("/api/v1/reports/17", params={"company_id": 7}, headers=headers).status_code == 404
    assert db.scalar.await_count == 2
    db.delete.assert_not_called()


def test_company_and_role_are_both_required(tenant):
    client, headers, _ = tenant
    assert client.get("/api/v1/companies/19/configuration", headers=headers).status_code == 403
    assert client.put("/api/v1/companies/7/configuration", headers=headers, json={}).status_code == 403
    assert client.get("/api/v1/reports/history", headers=headers).status_code == 403
    access.require_company({"company_ids":["7"],"roles":["viewer"]}, 7, False)
    access.require_company({"company_ids":[7],"roles":["editor"]}, 7, True)


def test_signed_access_token_contract(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    import jwt
    from cryptography.hazmat.primitives.asymmetric import rsa
    from fastapi import HTTPException

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    issuer = "https://identity.example.test"
    monkeypatch.setattr(settings, "oidc_issuer", issuer)
    monkeypatch.setattr(settings, "oidc_jwks_url", issuer + "/keys")
    monkeypatch.setattr(settings, "oidc_audience", "media-api")
    monkeypatch.setattr(access, "key_client", lambda _: SimpleNamespace(
        get_signing_key_from_jwt=lambda _: SimpleNamespace(key=key.public_key())))
    now = datetime.now(timezone.utc)
    claims = dict(iss=issuer, aud="media-api", sub="user-1", iat=now, exp=now+timedelta(minutes=5),
                  roles=["viewer"], company_ids=[7])
    def signed(values):
        return jwt.encode(values, key, algorithm="RS256", headers={"kid":"test"})
    assert access.verify_access_token(signed(claims))["company_ids"] == [7]
    for change in [dict(aud="different-api"), dict(iss="https://other.example.test"),
                   dict(exp=now-timedelta(minutes=1))]:
        with pytest.raises(HTTPException) as caught:
            access.verify_access_token(signed({**claims, **change}))
        assert caught.value.status_code == 401


@pytest.mark.parametrize("path",["live/status","ingestion/coverage"])
def test_coverage_requires_exactly_one_authorized_company(tenant,path):
    client,headers,_=tenant
    for query in ("","?company_id=19","?company_id=7&company_id=19"):
        assert client.get("/api/v1/"+path+query,headers=headers).status_code==403


def test_viewer_cannot_queue_recovery(tenant):
    client,headers,_=tenant
    assert client.post("/api/v1/ingestion/catch-up?company_id=7",headers=headers,json={}).status_code==403


def test_risk_policy_write_boundaries_and_actor(tenant, monkeypatch):
    from app.api.v1 import companies
    from fastapi import HTTPException
    client, headers, db = tenant
    url = "/api/v1/companies/7/configuration"
    save = AsyncMock(side_effect=HTTPException(status_code=409, detail="fixture"))
    monkeypatch.setattr(companies, "update_client_config", save)
    monkeypatch.setattr(access, "verify_access_token", lambda _: {
        "sub": "test-editor", "company_ids": [7], "roles": ["editor"]})
    valid = dict(medium_threshold=40, high_threshold=65, critical_threshold=85)
    for invalid in [dict(valid, critical_threshold=93),dict(valid,medium_threshold=17),
                    dict(valid,high_threshold=85),{"critical_threshold":85}]:
        assert client.put(url,headers=headers,json={"risk":invalid}).status_code == 422
    assert client.put("/api/v1/companies/8/configuration",headers=headers,json={"risk":valid}).status_code==403
    save.assert_not_awaited()
    assert client.put(url,headers=headers,json={"risk":valid}).status_code == 409
    assert save.await_args.kwargs["actor"] == "test-editor"
    db.commit.assert_not_awaited()


def test_bulk_report_delete_requires_editor_and_company_grant(tenant, monkeypatch):
    client, headers, db = tenant
    # Viewer cannot bulk delete owned company 7 reports
    assert client.request(
        "DELETE",
        "/api/v1/reports/bulk",
        headers=headers,
        json={"company_id": 7, "report_ids": [1, 2]},
    ).status_code == 403
    # Editor on company 7 cannot bulk delete foreign company 8 reports
    monkeypatch.setattr(access, "verify_access_token", lambda _: {
        "sub": "test-editor", "company_ids": [7], "roles": ["editor"]})
    assert client.request(
        "DELETE",
        "/api/v1/reports/bulk",
        headers=headers,
        json={"company_id": 8, "report_ids": [1, 2]},
    ).status_code == 403
    db.delete.assert_not_called()
