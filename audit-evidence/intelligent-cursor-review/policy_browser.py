"""Run from backend using the project environment and Playwright. No live configuration writes."""
import sys, json
from pathlib import Path
from contextlib import asynccontextmanager
from io import BytesIO
from PIL import Image
from playwright.sync_api import sync_playwright, expect
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
sys.path.insert(0,str(Path.cwd()))
from app.db.session import engine,get_db
from app.api.v1.companies import router
from app.services.risk_rule_service import risk_level_from_score
from app.schemas.client_configuration import RiskConfiguration

expect.set_options(timeout=30000)
out=Path(__file__).resolve().parent
keys=["medium_threshold","high_threshold","critical_threshold"]
def risk(*values):
    return dict(zip(keys,values))

@asynccontextmanager
async def lifespan(app):
    async with engine.connect() as conn:
        # Local temporary relations shadow the three production table names on this connection.
        await conn.execute(text("CREATE TEMP TABLE companies (LIKE public.companies)"))
        await conn.execute(text("INSERT INTO pg_temp.companies SELECT * FROM public.companies WHERE id=3"))
        await conn.execute(text("CREATE TEMP TABLE company_configurations (id serial primary key,company_id int unique, risk json, sources json,alerts json,reports json,features json,branding json,updated_at timestamptz default now())"))
        await conn.execute(text("CREATE TEMP TABLE risk_policy_audit (company_id int,actor text,previous_policy jsonb,new_policy jsonb)"))
        await conn.execute(text("INSERT INTO pg_temp.company_configurations(company_id,risk) VALUES(3,:policy)"),dict(policy=json.dumps(risk(40,65,85))))
        await conn.commit()
        async def session():
            async with AsyncSession(conn,expire_on_commit=False) as db:
                for table in ["companies","company_configurations","risk_policy_audit"]:
                    assert await db.scalar(text("SELECT to_regclass(:name)=to_regclass(:tmp)"),dict(name=table,tmp="pg_temp."+table))
                yield db
        app.state.conn=conn
        app.dependency_overrides[get_db]=session
        yield

    await engine.dispose()

app=FastAPI(lifespan=lifespan)
app.include_router(router)
url="/companies/3/configuration"
with TestClient(app) as api, sync_playwright() as pw:
    res=api.get(url)
    print("GET",res.status_code,flush=True)
    initial=res.json()
    assert initial["risk"]==risk(40,65,85)
    version=initial["configuration_version"]
    for case in [(17,65,85),(40,65,93),(40,85,85),(75,65,85),(40,65,50),(40,"65",85),(40,65.1,85)]:
        assert api.put(url,json=dict(expected_version=version,risk=risk(*case))).status_code==422
    assert api.get(url).json()["configuration_version"]==version
    assert api.put(url,json=dict(risk=risk(45,65,85))).status_code==409
    print("API validation passed",flush=True)
    b=pw.chromium.launch(channel="chrome")
    p=b.new_page(viewport=dict(width=1440,height=990))
    p.set_default_timeout(30000)
    failed=[]
    def transport(route):
        if route.request.method=="OPTIONS":
            return route.fulfill(status=204,headers={"Access-Control-Allow-Origin":"*","Access-Control-Allow-Methods":"GET, PUT, OPTIONS","Access-Control-Allow-Headers":"*"})
        print(route.request.method,flush=True)
        assert route.request.url.endswith(url)
        if route.request.method=="PUT" and not failed:
            failed.append(True)
            return route.fulfill(status=503,json={},headers={"Access-Control-Allow-Origin":"*"})
        response=api.request(route.request.method,url,json=route.request.post_data_json if route.request.method=="PUT" else None)
        route.fulfill(status=response.status_code,json=response.json(),headers={"Access-Control-Allow-Origin":"*"})
    p.route("**/companies/*/configuration",transport)
    p.goto("http://127.0.0.1:3000/risk",wait_until="domcontentloaded")
    sliders=[p.get_by_role("slider",name=n+" alert at") for n in ("Medium","High","Critical")]
    section=p.locator("section").filter(has=p.locator(".nova-range")).last
    save=p.get_by_role("button",name="Save thresholds")
    def check(values):
        for el,val in zip(sliders,values):
            expect(el).to_have_value(str(val))
            assert [el.get_attribute(k) for k in ("min","max","step")]==["18","92","1"]
    def snap(name):
        section.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
        p.wait_for_timeout(300)
        section.screenshot(path=out/(name+".png"))
    sliders[0].wait_for()
    check([40,65,85])
    for i,end in enumerate([45,70,90]):
        frames=[]
        for value in range([40,65,85][i],end+1):
            sliders[i].fill(str(value))
            p.wait_for_timeout(110)
            vals=[40,65,85]
            vals[i]=value
            check(vals)
            p.mouse.move(0,0)
            frames.append(Image.open(BytesIO(section.screenshot())))
        size=(max(im.width for im in frames),max(im.height for im in frames))
        frames=[im.crop((0,0,*size)) for im in frames]
        frames[0].save(out/(keys[i]+".webp"),save_all=True,append_images=frames[1:],duration=300,loop=0,lossless=True)
        p.get_by_text("Discard changes",exact=True).click()
        check([40,65,85])
    for i,value in [(0,75),(1,88),(2,50),(1,85)]:
        sliders[i].fill(str(value))
        vals=[40,65,85]
        vals[i]=value
        check(vals)
        expect(save).to_be_disabled()
        expect(section.get_by_role("alert")).to_be_visible()
        if i==0: snap("invalid")
        p.get_by_text("Discard changes",exact=True).click()
    sliders[0].press("Home")
    sliders[2].press("End")
    check([18,65,92])
    snap("bounds")
    p.get_by_text("Discard changes",exact=True).click()
    sliders[1].fill("70")
    save.click()
    retry=p.get_by_role("button",name="Save failed")
    expect(retry).to_be_visible()
    assert api.get(url).json()["risk"]==risk(40,65,85)
    check([40,70,85])
    snap("failed")
    retry.click()
    expect(p.get_by_text("Saved thresholds",exact=True)).to_be_visible()
    check([40,70,85])
    snap("saved")
    assert api.get(url).json()["risk"]==risk(40,70,85)
    p.goto("http://127.0.0.1:3000/analytics",wait_until="domcontentloaded")
    p.goto("http://127.0.0.1:3000/risk",wait_until="domcontentloaded")
    check([40,70,85])
    if "--restart" in sys.argv:
        import time
        print("Ready for frontend restart",flush=True)
        p.goto("about:blank")
        marker=Path(sys.argv[sys.argv.index("--restart")+1])
        for _ in range(240):
            if marker.exists():
                break
            time.sleep(1)
        assert marker.exists()
        p.goto("http://127.0.0.1:3000/risk",wait_until="domcontentloaded",timeout=90000)
    p.reload()
    check([40,70,85])
    snap("refresh")
    latest=api.get(url).json()
    updated=api.put(url,json=dict(expected_version=latest["configuration_version"],risk=risk(45,70,85)))
    assert updated.status_code==200
    sliders[2].fill("90")
    save.click()
    reload=p.get_by_text("Reload latest policy",exact=True)
    expect(reload).to_be_visible()
    snap("conflict")
    reload.click()
    check([45,70,85])
    cfg=RiskConfiguration(**api.get(url).json()["risk"])
    assert [risk_level_from_score(score,cfg) for score in [18,45,50,70,80,85,90,92]]==["low","medium","medium","high","high","critical","critical","critical"]
    assert api.portal.call(app.state.conn.scalar,text("SELECT count(*) FROM pg_temp.risk_policy_audit"))==2
    assert api.portal.call(app.state.conn.scalar,text("SELECT risk FROM pg_temp.company_configurations WHERE company_id=3"))==risk(45,70,85)
    b.close()
print("PASS temporary PostgreSQL policy persistence, classification, audit, conflict and browser controls")
