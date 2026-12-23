## TLDR

The backend uses FastAPI routers, synchronous SQLAlchemy sessions, MySQL migrations, a transactional task service, and a polling simulated executor. The service layer owns state transitions and allocation triggers.

## 背景

### 前置条件

The backend runs as one process with MySQL 8 and UTC timestamps.

### 现有问题与需求

The application needs typed task input, consistent lifecycle rules, and cluster views derived from persisted allocations.

### 目标

- Implement task, node, and summary endpoints.
- Enforce legal state transitions and release resources after terminal transitions.
- Initialize schema and demo nodes through Alembic.

## 设计概述

### 核心特性

- Pydantic validates request names, GPU counts, and positive durations.
- SQLAlchemy transactions hold the task update and rescheduling together.
- Startup reconciliation evaluates due simulated tasks and schedules queued work.

### 架构设计

```mermaid
flowchart TD
    Router[FastAPI router] --> TaskService[TaskService]
    TaskService --> Scheduler[Scheduler]
    Scheduler --> ORM[SQLAlchemy models and session]
    Executor[Simulated executor] --> Scheduler
    ORM --> MySQL[(MySQL 8)]
```

### 组件职责

| Component | Responsibility | Key interfaces |
| --- | --- | --- |
| `api/v1` | HTTP endpoint handling | Tasks, nodes, cluster routers |
| `TaskService` | Submit and transition tasks | `submit`, `transition` |
| `cluster_service` | Serialize node and summary state | `get_nodes`, `get_summary` |
| `simulated_executor` | Poll due tasks | `run_executor`, `run_once` |

## 詳細設計

### 接口与数据结构

`TaskRead` includes task fields and the related node name. Task listing supports status filtering and bounded pagination. Error objects use `code` and `message`.

### 关键算法 / 实现

The `idx_status_created` index supports queue ordering. Startup migration seeds `node-a` with four GPUs and `node-b` with two GPUs. The API image applies Alembic migrations before starting Uvicorn.

### 目录架构

`core/app/api` contains routers and error mapping. `core/app/services`, `scheduler`, `executor`, `models`, and `schemas` contain the business layers. `core/migrations` contains Alembic configuration and revisions.

### 异常与边界

Only one scheduler process is supported. The executor is process-local, and timed tasks are completed by polling.

## 测试与评估

Integration tests use a separate `compute_platform_test` database. API validation and state rules are covered at service level, with API behavior also exposed through FastAPI's generated OpenAPI schema.

### 验证状态

Ruff and MySQL lifecycle and concurrency tests are included in the project verification commands.

## 总结

The backend keeps business transitions in a small task service and leaves HTTP serialization and schema management in their usual FastAPI and Alembic entry points.
