import json
import redis.asyncio as redis
from app.core.config import settings

async def publish_live_event(event_type: str, company_id: int, payload: dict | None = None):
    try:
        message = json.dumps({
            "type": event_type,
            "payload": {**(payload or {}), "company_id": company_id},
        })
        async with redis.from_url(settings.redis_url) as client:
            await client.publish("nova:live_events", message)
    except Exception:
        pass
