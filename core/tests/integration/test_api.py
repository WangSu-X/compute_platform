from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.errors import register_error_handlers
from app.api.v1 import router
from app.db import get_session
from app.models import Node


def test_task_and_cluster_api(session_factory):
    with session_factory() as session:
        session.add_all([Node(name="node-a", gpu_count=4), Node(name="node-b", gpu_count=2)])
        session.commit()

    app = FastAPI()
    app.include_router(router)
    register_error_handlers(app)

    def get_test_session():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = get_test_session
    with TestClient(app) as client:
        created = client.post(
            "/api/v1/tasks",
            json={"name": "  api task  ", "gpu_count": 2},
        )
        assert created.status_code == 201
        task = created.json()
        assert task["name"] == "api task"
        assert task["status"] == "RUNNING", client.get("/api/v1/nodes").json()

        assert client.get("/api/v1/tasks", params={"status": "RUNNING"}).json()["total"] == 1
        assert client.get(f"/api/v1/tasks/{task['id']}").status_code == 200
        assert sum(node["used_gpu_count"] for node in client.get("/api/v1/nodes").json()) == 2
        assert client.get("/api/v1/cluster/summary").json()["used_gpu_count"] == 2
        assert client.post(f"/api/v1/tasks/{task['id']}/complete").status_code == 200
        conflict = client.post(f"/api/v1/tasks/{task['id']}/cancel")
        assert conflict.status_code == 409
        assert conflict.json()["code"] == "invalid_transition"
        assert client.get("/api/v1/tasks/99999").status_code == 404
        assert client.post("/api/v1/tasks", json={"name": "invalid", "gpu_count": 5}).status_code == 422
