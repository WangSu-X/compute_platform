import asyncio

from app.config import settings
from app.db import SessionLocal
from app.scheduler.scheduler import scheduler


async def run_executor() -> None:
    while True:
        await asyncio.to_thread(run_once)
        await asyncio.sleep(settings.scheduler_interval_seconds)


def run_once() -> None:
    with SessionLocal() as session:
        scheduler.complete_due(session)
