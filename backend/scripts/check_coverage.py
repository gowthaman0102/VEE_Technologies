"""Print per-day published article coverage and ingestion checkpoints.

Usage:
    python backend/scripts/check_coverage.py [--days 90] [--company-id ID]
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.db.session import AsyncSessionLocal, engine
from app.services.active_company_profile_service import get_active_company_profile
from app.services.ingestion_catchup_service import get_coverage_report


async def _main(days: int, company_id: int | None) -> int:
    try:
        async with AsyncSessionLocal() as db:
            target_company_id = company_id
            if target_company_id is None:
                profile = await get_active_company_profile(db)
                if profile is None:
                    print("No active company configured.", file=sys.stderr)
                    return 1
                target_company_id = profile.company_id

            report = await get_coverage_report(
                db,
                company_id=target_company_id,
                days=days,
            )
    finally:
        await engine.dispose()

    print(f"Company ID: {report['company_id']} | Lookback: {report['days']} days")
    print("")
    print("=== Source Checkpoints ===")
    if not report["sources"]:
        print("(none yet)")
    else:
        for src in report["sources"]:
            err = f" | error={src['last_error']}" if src.get("last_error") else ""
            print(
                f"  {src['source_key']:<32} status={src['status']:<12} "
                f"covered_through={src.get('covered_through') or 'None'} "
                f"windows={src.get('windows_done', 0)}/{src.get('windows_total', 0)}{err}"
            )

    print("")
    print("=== Daily Coverage (published_at UTC) ===")
    print(f"{'Date':<12} {'Articles':>8} {'Processed':>10}  Status")
    print("-" * 52)
    covered_days = 0
    for day in report["coverage"]:
        if day["article_count"] > 0:
            covered_days += 1
        print(
            f"{day['date']:<12} {day['article_count']:>8} {day['processed_count']:>10}  {day['status']}"
        )

    print("-" * 52)
    print(
        f"Days with articles: {covered_days}/{len(report['coverage'])}"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect ingestion coverage across the last N days."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=settings.backfill_max_days,
        help=f"Number of days to inspect (default: {settings.backfill_max_days})",
    )
    parser.add_argument(
        "--company-id",
        type=int,
        default=None,
        help="Optional company ID (defaults to active company profile)",
    )
    args = parser.parse_args()
    return asyncio.run(_main(args.days, args.company_id))


if __name__ == "__main__":
    raise SystemExit(main())
