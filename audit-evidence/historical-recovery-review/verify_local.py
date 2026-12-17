"""Read-only reconciliation of the local OpenAI example and application surfaces."""

from pathlib import Path
import sys, asyncio, json, time, os
from datetime import date
from sqlalchemy import text
from sqlalchemy.engine import make_url
import httpx

out = Path(__file__).resolve().parent
sys.path.insert(0, str(out.parents[1] / "backend"))
from app.core.config import settings
from app.db.celery_session import CeleryAsyncSessionLocal


async def run():
    assert make_url(settings.database_url).host in ("127.0.0.1", "localhost")
    async with CeleryAsyncSessionLocal() as db:
        cid = (
            await db.execute(text("SELECT id FROM companies WHERE name='OpenAI' AND is_active"))
        ).scalar_one()
        rows = (
            await db.execute(
                text("""SELECT r.article_id,r.day, r.stage='complete',
              (a.published_at AT TIME ZONE 'UTC')::date, a.embedding IS NOT NULL
              FROM recovery_processing r JOIN articles a ON r.article_id=a.id AND r.company_id=a.company_id
              WHERE r.archive AND r.company_id=:cid"""),
                dict(cid=cid),
            )
        ).all()
        assert rows and all(day == publication for _, day, _, publication, _ in rows)
        duplicates = await db.scalar(
            text("""SELECT count(*) FROM (SELECT a.source_name,a.external_id
            FROM articles a JOIN recovery_processing r ON r.article_id=a.id WHERE r.archive AND r.company_id=:cid
            GROUP BY 1,2 HAVING count(*)>1) dupe"""),
            dict(cid=cid),
        )
        assert not duplicates
    ids = {r[0] for r in rows}
    times = {}
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000/api/v1/", timeout=45) as client:

        async def read(path, **kwargs):
            t = time.perf_counter()
            response = await client.get(path, params=dict(company_id=cid, **kwargs))
            times.setdefault(path, []).append(round((time.perf_counter() - t) * 1000))
            response.raise_for_status()
            return response.json()

        coverage = await read("ingestion/coverage", days=87)
        summary = coverage["summary"]
        assert summary["inserted"] == len(ids)
        overview = await read("dashboard/overview")
        articles = await read("dashboard/articles", metric="total")
        feed = await read("dashboard/intelligence", limit=10000)
        risk = set()
        for page in range(1, 101):
            data = await read(
                "dashboard/risk-analytics/drilldown",
                metric="total_assessments",
                page=page,
                page_size=100,
            )
            risk.update(item["article_id"] for item in data["items"])
            if page * 100 >= data["total"]:
                break
        period = dict(start="2026-11-01T00:00:00Z", end="2026-11-01T23:59:59Z")
        analytics = await read("analytics/overview", **period)
        search = await read("search/keyword", q="OpenAI", **period)
        report = await read("reports", start_date=period["start"], end_date=period["end"])
    result = dict(
        publication_dates_verified=len(rows),
        embeddings=sum(r[4] for r in rows),
        finished=sum(r[2] for r in rows),
        overview_total=overview["total_articles"],
        overview_recovered=len(ids.intersection(r["article_id"] for r in articles["items"])),
        intelligence_recovered=len(ids.intersection(r["article_id"] for r in feed["items"])),
        risk_recovered=len(ids & risk),
        nov1_analytics=analytics["total_articles"],
        nov1_search_recovered=len(ids.intersection(r["article_id"] for r in search["results"])),
        nov1_report=report["total_articles"],
        timings_ms=times,
    )
    print(result, flush=True)
    (out / "verification.json").write_text(json.dumps(result, indent=2))
    assert result["overview_recovered"] == len(rows)
    assert (
        min(
            result[k]
            for k in (
                "intelligence_recovered",
                "risk_recovered",
                "nov1_analytics",
                "nov1_search_recovered",
                "nov1_report",
            )
        )
        > 0
    )
    columns = [
        "attempted",
        "outcomes",
        "eligible",
        "prior_total",
        "prior_pending",
        "processed",
        "processing_retry",
        "processing_failed",
        "skipped_processing",
        "windows_total",
        "windows_done",
        "pending",
        "partial",
        "failed",
        "retrying",
        "unavailable",
        "discovered",
        "inserted",
        "duplicates",
        "rejected",
        "processing_backlog",
    ]
    metrics = {k: summary[k] for k in columns}
    print(metrics)
    lines = [
        "# Daily coverage for OpenAI",
        "",
        "UTC snapshot on 13 December 2026. The open day is excluded from date totals. Counts include the open day. Processing also includes prior work.",
        "Each row shows Google News RSS. GDELT is unavailable for publication coverage on every row because its index time cannot establish publication. NewsAPI was disabled.",
        "Existing counts exclude this recovery run. Finished counts use the processing outbox. Pending days have no successful search yet. Partial means the RSS response cannot prove completeness.",
        "",
        " | ".join(columns),
        " | ".join("---" for _ in columns),
        " | ".join(str(metrics[k]) for k in columns),
        "",
        "Day | Existing | RSS state | Found | Added | Duplicate | Rejected | Finished | Reason",
        "---|---:|---|---:|---:|---:|---:|---:|---",
    ]
    for entry in coverage["coverage"]:
        r = next(r for r in entry["sources"] if r["source_key"] == "google_news_company")
        n = sum(row[2] for row in rows if row[1].isoformat() == entry["date"])
        lines.append(
            " | ".join(
                map(
                    str,
                    [
                        entry["date"],
                        entry["article_count"] - r["inserted"],
                        r["status"],
                        r["discovered"],
                        r["inserted"],
                        r["duplicates"],
                        r["rejected"],
                        n,
                        r["reason"] or "-",
                    ],
                )
            )
        )
    (out / "DAILY-COVERAGE-REPORT.md").write_text("\n".join(lines) + "\n")


asyncio.run(run())
