from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.errors import (
    GpuCountTooLargeError,
    InvalidTransitionError,
    NodeNotFoundError,
    TaskNotFoundError,
)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(TaskNotFoundError)
    @app.exception_handler(NodeNotFoundError)
    async def not_found(request: Request, error: Exception) -> JSONResponse:
        return JSONResponse(status_code=404, content={"code": "not_found", "message": str(error)})

    @app.exception_handler(InvalidTransitionError)
    async def conflict(request: Request, error: Exception) -> JSONResponse:
        return JSONResponse(status_code=409, content={"code": "invalid_transition", "message": str(error)})

    @app.exception_handler(GpuCountTooLargeError)
    async def invalid_gpu_count(request: Request, error: Exception) -> JSONResponse:
        return JSONResponse(status_code=422, content={"code": "gpu_count_too_large", "message": str(error)})
