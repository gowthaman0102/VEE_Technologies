"""Opt-in semantic checks in the disposable report-rehearsal database."""
from datetime import datetime, timezone
import json
import os
import time
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy import text
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.article import Article
from app.models.article_triage import ArticleTriage
from app.services.article_embedding_service import embed_article

OUT = Path(__file__).parent
QUERY = "Solar batteries store renewable electricity for the power grid."
CONTENTS = [
    ("Solar power storage", QUERY, 1),
    ("Grid batteries", "Battery farms supply clean electricity and store solar energy.", 1),
    ("Orchard harvest", "Apples and pears ripen on fruit trees during autumn harvest.", 1),
    ("Second tenant", QUERY, 2),
    ("Obsolete vector model", QUERY, 1),
]


async def seed():
    async with AsyncSessionLocal() as db:
        for index, (title, content, company) in enumerate(CONTENTS):
            row = Article(title=title, source_name="Fixture News", source_type="fixture",
                          company_id=company, url=f"https://example.invalid/news/{index}", cleaned_content=content,
                          extraction_status="success", published_at=datetime.now(timezone.utc))
            db.add(row)
            await db.flush()
            db.add(ArticleTriage(article_id=row.id, company_id=company, company_name=f"Company {company}",
                                 event_type="update", summary=title, why_it_matters=content,
                                 potential_impact="fixture", urgency="low", confidence=1.0,llm_model="fixture"))
            result = await embed_article(db,row)
            assert result.status == "success" and result.dimensions == settings.embedding_dimensions
            if title == "Obsolete vector model":
                row.embedding_model = "retired-fixture-model"
                await db.commit()
        return await db.scalar(text("SELECT extversion FROM pg_extension WHERE extname='vector'"))


def verify_semantic(api, admin, viewer):
    assert settings.embedding_provider == "sentence-transformers"
    version = api.portal.call(seed)
    path = "/api/v1/semantic-search?company_id=1"
    response = api.post(path, headers=admin, json={"query":QUERY})
    assert response.status_code == 200
    items = response.json()["results"]
    assert [v["title"] for v in items] == [r[0] for r in CONTENTS[:3]]
    assert all(v["publisher_name"] and v["collected_at"] for v in items)
    assert all(abs(v["similarity"]+v["distance"]-1)<1e-7 for v in items)
    assert api.post(path, headers=viewer, json={"query":QUERY}).status_code == 403
    assert api.post(path,headers=admin,json={"query":""}).status_code == 422
    unrelated = api.post(path,headers=admin,json={"query":"Baroque violin sonatas and chamber music","minimum_similarity":0.8})
    assert unrelated.status_code == 200 and unrelated.json()["count"] == 0
    evidence = {"provider":settings.embedding_provider,"model":settings.embedding_model,"dimensions":settings.embedding_dimensions,
                "pgvector":version, "ranking":[[v["title"],v["similarity"]] for v in items],
                "unrelatedAt0.8":0,"foreignCompany":403,"emptyQuery":422,"browser":[]}
    (OUT/"semantic-verification.json").write_text(json.dumps(evidence,indent=2))
    base = os.environ.get("NOVA_SEMANTIC_WEB")
    if not base:
        return
    from playwright.sync_api import sync_playwright
    assert urlsplit(base).hostname in ("127.0.0.1","localhost")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for width, mode in [(w, m) for w in (1440,360) for m in ("balanced","immersive","minimal","reduce")]:
            page = browser.new_page(viewport={"width":width,"height":900},has_touch=width==360)
            # Route the development browser to the real ASGI endpoints and isolated pgvector database.
            def transport(route):
                req = route.request
                parsed = urlsplit(req.url)
                target = parsed.path + ("?" + parsed.query if parsed.query else "")
                cors = {"access-control-allow-origin":base,"access-control-allow-methods":"GET, POST",
                        "access-control-allow-headers":"content-type"}
                if req.method == "OPTIONS":
                    route.fulfill(status=204,headers=cors)
                else:
                    if parsed.path.endswith("/semantic-search"):
                        time.sleep(0.35)  # Controlled network delay, actual request and response.
                    result = api.request(req.method,target,content=req.post_data_buffer,
                                         headers={**admin,"Content-Type":"application/json"})
                    route.fulfill(status=result.status_code,body=result.content,
                                  headers={**cors,"content-type":result.headers.get("content-type","application/json")})
            page.route("http://127.0.0.1:8000/api/v1/**",transport)
            page.add_init_script("""window.motionLog=[];document.addEventListener('animationstart',e=>{
              const node=e.target;
              if(node.matches('button[data-scan],.nova-results li,.match-score')) window.motionLog.push({
                duration:getComputedStyle(node,e.pseudoElement||null).animationDuration,animation:e.animationName,delay:getComputedStyle(node,e.pseudoElement||null).animationDelay,
                surface:node.matches('.match-score')?'score':node.matches('li')?'row':'scan'
              });
            });""")
            page.goto(base+"/search",wait_until="domcontentloaded")
            page.wait_for_function("document.documentElement.dataset.motion === 'balanced'")
            if mode == "reduce":
                page.emulate_media(reduced_motion="reduce")
            else:
                page.get_by_label("Motion", exact=True).select_option(mode)
                page.wait_for_function("mode => document.documentElement.dataset.motion === mode",arg=mode)
            page.get_by_role("button",name="semantic",exact=True).click()
            page.get_by_placeholder("Describe the news or topic you want to find...").fill(QUERY)
            page.get_by_role("button",name="Search",exact=True).press("Enter")
            page.locator(".match-score").first.wait_for(state="visible")
            scores = page.locator(".match-score").all_text_contents()
            assert scores == [f"Similarity {v['similarity']:.3f}" for v in items]
            page.wait_for_timeout(400)
            events=page.evaluate("window.motionLog")
            if mode in ("balanced","immersive"):
                assert {"scan","row","score"} <= {e["surface"] for e in events}, events
                assert len({e["delay"] for e in events if e["surface"]=="row"}) == 3
            elif mode == "reduce":
                assert not events, events
            else:
                assert all(float(e["duration"].removesuffix("s")) < 0.001 for e in events), events
            assert page.locator("button[data-scan]").count() == 0
            if mode == "balanced":
                page.locator(".nova-results").screenshot(path=OUT/f"semantic-fixture-{width}.png",style="nextjs-portal{display:none!important}")
            evidence["browser"].append({"width":width,"mode":mode,"scoreLabels":scores,"events":events})
            (OUT/"semantic-verification.json").write_text(json.dumps(evidence,indent=2))
            page.close()
        browser.close()
