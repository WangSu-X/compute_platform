# Mini AI Computing Platform

A small, runnable task-management platform with a Vue 3 dashboard, FastAPI API, MySQL 8 persistence, and a simulated GPU scheduler. The demo cluster starts with `node-a` providing four GPUs and `node-b` providing two GPUs.

## Start the platform

Requirements are Docker Compose, Node.js 22 or newer, and uv. From the repository root run:

```bash
make up
```

Open `http://localhost:8080`. The API is available at `http://localhost:8000`, with interactive API documentation at `/docs`. Stop the services with `make down`.

For local development, start MySQL with `docker compose -f deploy/docker-compose.yml up -d mysql`, then run `cd core && uv sync --group dev && uv run alembic upgrade head && uv run uvicorn app.main:app --reload`. Run the UI separately with `cd front && npm ci && npm run dev`.

## API

All task and cluster endpoints use `/api/v1`.

| Method | Path | Description |
| --- | --- | --- |
| POST | `/tasks` | Submit a task with `name`, `gpu_count`, and optional positive `duration_seconds` |
| GET | `/tasks` | List tasks with optional `status`, `page`, and `page_size` |
| GET | `/tasks/{id}` | Read a task |
| POST | `/tasks/{id}/complete` | Manually complete a running task |
| POST | `/tasks/{id}/cancel` | Cancel a queued or running task |
| GET | `/nodes` | Show node capacity and GPU ownership |
| GET | `/cluster/summary` | Show GPU and task totals |

Invalid transitions return HTTP 409. Validation failures return HTTP 422. Missing tasks return HTTP 404.

## Scheduling and runtime

Tasks are ordered by creation time and ID. Nodes use Best Fit, with node name as a deterministic tie-breaker. A task occupies the lowest available GPU indices on one node. The allocator derives usage from running task allocations and locks node rows within a transaction. A process-local lock protects the single-instance scheduler. Running tasks with a duration are completed by a polling executor, and manual completion uses the same state transition service.

The conservative backfill policy uses known completion times for running tasks and timed backfill candidates. It admits a candidate only when its expected completion does not move the queue head's earliest feasible start. Tasks without a duration are not backfilled. The two-node demo cluster and lack of distributed scheduling are intentional constraints. Nodes are statically seeded by the initial Alembic migration. Execution is simulated and does not launch GPU workloads.

## Development checks

```bash
make test
make lint
```

Integration tests use `TEST_DATABASE_URL`, defaulting to `mysql+pymysql://platform:platform@127.0.0.1:3306/compute_platform_test`. The API uses `DATABASE_URL`, defaulting to the local `compute_platform` database.

## Design

The architecture and implementation notes are in [`docs/design/00-overview.md`](docs/design/00-overview.md), [`docs/design/01-scheduler.md`](docs/design/01-scheduler.md), [`docs/design/02-backend.md`](docs/design/02-backend.md), and [`docs/design/03-frontend.md`](docs/design/03-frontend.md). Python style and git conventions are in [`docs/spec/编码规范.md`](docs/spec/编码规范.md).
