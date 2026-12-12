"""Only called on the isolated signed-token rehearsal database."""
import json
import math
import platform
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode

import psutil
from sqlalchemy import text
from app.db.session import AsyncSessionLocal
from app.ingestion.types import CollectedArticle
from app.services.article_service import save_collected_article
from semantic_rehearsal import QUERY


async def populate():
    async with AsyncSessionLocal() as db:
        await db.execute(text("""
            INSERT INTO articles(company_id,title,url,source_name,source_type,published_at,
                                 cleaned_content,extraction_status,embedding,embedding_model)
            SELECT a.company_id,a.title||n,'https://example.invalid/load/'||n,a.source_name,
                   a.source_type,now()-n*interval '10 minutes',a.cleaned_content,
                   a.extraction_status,a.embedding,a.embedding_model
            FROM generate_series(1,2000) n JOIN articles a ON a.id=1+n%4
        """))
        await db.execute(text("""
            INSERT INTO article_triages(article_id,company_id,company_name,event_type,summary,
                                        why_it_matters,evidence,potential_impact,urgency,confidence,llm_model)
            SELECT id,company_id,'Company '||company_id,'update',title,cleaned_content,'[]'::json,'fixture','low',1,'fixture'
            FROM articles WHERE id>5
        """))
        await db.commit()
        return await db.scalar(text("SELECT count(*) FROM articles"))


async def ingest(i):
    async with AsyncSessionLocal() as db:
        item = CollectedArticle(source_name="Fixture", source_type="fixture",title=f"News {i}",
                                url=f"https://example.invalid/insert/{i}",published_at=datetime.now(timezone.utc))
        _, created = await save_collected_article(db,item,company_id=1)
        assert created


async def connections():
    async with AsyncSessionLocal() as db:
        return await db.scalar(text("SELECT count(*) FROM pg_stat_activity WHERE datname=current_database()"))


def benchmark(api, admin, viewer):
    assert api.portal.call(populate)==2005
    routes=["dashboard/overview","dashboard/intelligence","analytics/overview",
            "companies/active","analytics/risk/trend","semantic-search","ingestion","reports/generate"]
    def sample(i):
        route=routes[i%8]
        company,headers=(2,viewer) if (i//8)%2 and i%8<5 else (1,admin)
        path="/api/v1/"+route+f"?company_id={company}"
        if route.startswith("analytics/"):
            end=datetime.now(timezone.utc)
            path+="&"+urlencode({"start":end-timedelta(days=7),"end":end})
        start=time.perf_counter()
        if route=="ingestion":
            api.portal.call(ingest,i)
            code=200
        elif route=="reports/generate":
            response=api.post(path,headers=headers,json={"company_id":1,"report_type":"daily"})
            code=response.status_code
            assert code==200 and response.json()["status"]=="success"
        elif route=="semantic-search":
            response=api.post(path,headers=headers,json={"query":QUERY})
            code=response.status_code
            assert code==200 and response.json()["count"]>0
        else:
            response=api.get(path,headers=headers)
            code=response.status_code
            if route=="companies/active":
                assert response.json()["id"]==company
        return route,round((time.perf_counter()-start)*1000,2),code

    process=psutil.Process()
    memory=[]
    sessions=[]
    start=time.perf_counter()
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending=[pool.submit(sample,i) for i in range(96)]
        while any(not job.done() for job in pending):
            memory.append(process.memory_info().rss)
            sessions.append(api.portal.call(connections))
            time.sleep(.1)
        results=[job.result() for job in pending]
    elapsed=time.perf_counter()-start
    def stats(rows):
        times=sorted(ms for _,ms,_ in rows)
        return dict(samples=len(rows),errors=sum(c!=200 for _,_,c in rows),
                    **{f"p{p}":times[math.ceil(p*len(times)/100)-1] for p in (50,95,99)})
    report=dict(cpu=platform.processor(),logicalCPUs=psutil.cpu_count(),ramGiB=round(psutil.virtual_memory().total/2**30,1),
                peakSampledRSSMiB=round(max(memory)/2**20,1),maxConnections=max(sessions),initialArticles=2005,
                concurrency=4,operationsPerSecond=round(len(results)/elapsed,2),overallMs=stats(results),
                byRouteMs={r:stats([row for row in results if row[0]==r]) for r in routes})
    Path(__file__).with_name("mixed-load.json").write_text(json.dumps(report,indent=2))
    assert not report["overallMs"]["errors"],report
