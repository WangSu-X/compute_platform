from fastapi import APIRouter

from app.api.v1 import cluster, nodes, tasks

router = APIRouter(prefix="/api/v1")
router.include_router(tasks.router)
router.include_router(nodes.router)
router.include_router(cluster.router)
