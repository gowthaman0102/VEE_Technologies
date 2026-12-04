import asyncio
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


async def check_articles():
    engine = create_async_engine(os.environ["DATABASE_URL"])
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text(
                "SELECT id, url, source_name FROM articles "
                "WHERE url LIKE '%pcmagcom.com%' OR url LIKE '%dwenglish.com%'"
            ))
            print(result.fetchall())
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(check_articles())
