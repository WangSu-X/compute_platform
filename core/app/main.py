import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.v1 import router
from app.db import SessionLocal
from app.executor.simulated_executor import run_executor
from app.scheduler.scheduler import scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    with SessionLocal() as session:
        scheduler.reconcile(session)
    executor = asyncio.create_task(run_executor())
    yield
    executor.cancel()
    try:
        await executor
    except asyncio.CancelledError:
        pass


app = FastAPI(title="Mini AI Computing Platform", version="1.0.0", lifespan=lifespan)
app.include_router(router)
register_error_handlers(app)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
