"""Called only by the disposable PostgreSQL rehearsal after fixture setup."""
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url

if __name__ == "__main__":
    url = make_url(os.environ["DATABASE_URL"])
    assert url.host == "127.0.0.1" and url.database == "fixture" and url.username == "release_audit"
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
    from app.core import access
    from app.core.config import settings
    from app.main import app

    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    issuer = "https://fixture.invalid"
    now = datetime.now(timezone.utc)
    def identity(company, role):
        token = jwt.encode(dict(iss=issuer, aud="fixture", sub=f"fixture-{company}", iat=now,
                                exp=now+timedelta(minutes=5), roles=[role], company_ids=[company]),
                           private, algorithm="RS256")
        return {"Authorization": "Bearer " + token}

    with TestClient(app) as api, patch.object(settings, "oidc_issuer", issuer), patch.object(settings, "oidc_jwks_url", issuer+"/keys"), patch.object(settings, "oidc_audience","fixture"), patch.object(access,"key_client",return_value=SimpleNamespace(get_signing_key_from_jwt=lambda _: SimpleNamespace(key=private.public_key()))):
        admin, viewer = identity(1,"admin"), identity(2,"viewer")
        root = "/api/v1/reports"
        for company, headers in [(1,admin),(2,viewer)]:
            assert api.get("/api/v1/companies/active",headers=headers).json()["id"] == company
        assert api.post(root+"/generate",json={"company_id":2,"report_type":"daily"},headers=viewer).status_code == 403
        result = api.post(root+"/generate",json={"company_id":1,"report_type":"daily"},headers=admin)
        assert result.status_code == 200 and result.json()["status"] == "success"
        batch = api.get(root+"/history?company_id=1",headers=admin).json()["items"][0]
        assert set(batch["formats"]) == {"csv","xlsx","pdf"}
        assert api.get(root+"/history?company_id=2",headers=viewer).json()["items"] == []
        for item in batch["formats"].values():
            path = root + "/" + str(item["id"]) + "/download"
            own = api.get(path,headers=admin)
            assert own.status_code == 200 and len(own.content)
            assert api.get(path,headers=viewer).status_code == 404

        if os.environ.get("NOVA_SEMANTIC_REHEARSAL") == "1":
            from semantic_rehearsal import verify_semantic
            verify_semantic(api, admin, viewer)
            from mixed_load import benchmark
            benchmark(api, admin, viewer)
        # Ownership checks use the same in-process API and a real isolated database.
        schedule_payload = {"name":"Audit schedule", "report_type":"daily", "is_active":False}
        schedules = "/api/v1/companies/1/report-schedules"
        saved = api.post(schedules, json=schedule_payload, headers=admin)
        assert saved.status_code == 201
        sid = saved.json()["id"]
        assert api.get(schedules, headers=viewer).status_code == 403
        assert api.delete(f"/api/v1/report-schedules/{sid}",headers=viewer).status_code == 404
        assert api.delete(f"/api/v1/report-schedules/{sid}",headers=admin).is_success
        # Keep this measurement separate from client-like concurrent worker tests.
        def read_overview(i):
            company, headers = (1,admin) if i % 2 == 0 else (2,viewer)
            start = time.perf_counter()
            res = api.get(f"/api/v1/dashboard/overview?company_id={company}", headers=headers)
            return 1000*(time.perf_counter()-start), res.status_code
        start = time.perf_counter()
        with ThreadPoolExecutor(max_workers=4) as pool:
            samples = list(pool.map(read_overview, range(40)))
        elapsed = time.perf_counter()-start
        latencies = sorted(ms for ms,_ in samples)
        report = {"requests":40, "concurrency":4, "errors":sum(code!=200 for _,code in samples),
                  "requestsPerSecond":round(40/elapsed,2),
                  "latencyMs":{f"p{p}":round(latencies[math.ceil(len(samples)*p/100)-1],2) for p in (50,95,99)}}
        assert report["errors"] == 0
        (Path(__file__).parent/"repeat-api-performance.json").write_text(json.dumps(report,indent=2))
