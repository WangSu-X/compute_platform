## TLDR

This project provides a single-instance simulated GPU task platform. A Vue 3 dashboard calls a FastAPI service backed by MySQL. Task state changes and allocations are coordinated through a scheduler lock, transactional writes, and locked node rows. Ruff, pytest, Vue type-checking, and the production frontend build validate the implementation.

## 背景

### 前置条件

The platform targets one backend process and a statically configured small GPU cluster. It simulates workload execution and does not require physical GPUs.

### 现有问题与需求

The application needs a reproducible end-to-end demonstration of task submission, queuing, allocation, completion, cancellation, and resource release.

### 目标

- Support a persisted task lifecycle and single-node GPU allocation.
- Prevent duplicate GPU allocation during concurrent writes.
- Expose the task and cluster state through a web dashboard and REST API.
- Run the service and database with Docker Compose.

## 设计概述

### 核心特性

- FIFO task ordering with deterministic Best Fit node selection.
- GPU indices stored on each running task and usage derived from those records.
- Automatic completion for simulated tasks with a duration.
- Vue Query polling refreshes server state every three seconds.

### 架构设计

```mermaid
flowchart LR
    Browser[Vue dashboard] --> API[FastAPI REST API]
    API --> Service[Task and cluster services]
    Service --> Scheduler[Scheduler and policy]
    Scheduler --> Database[(MySQL 8)]
    Executor[Simulated executor] --> Service
```

### 组件职责

| Component | Responsibility | Key interfaces |
| --- | --- | --- |
| API routers | HTTP validation and response serialization | `/api/v1/tasks`, `/nodes`, `/cluster/summary` |
| TaskService | Transactional task state changes | `submit`, `transition` |
| Scheduler | Allocation and release-triggered scheduling | `schedule`, `reconcile`, `complete_due` |
| Vue dashboard | Cluster visualization and task operations | `DashboardView.vue` |

## 詳細設計

### 关键流程

```mermaid
sequenceDiagram
    Browser->>API: Submit task
    API->>TaskService: Validate and persist QUEUED task
    TaskService->>Scheduler: Schedule within transaction
    Scheduler->>Database: Lock nodes and save allocation
    API-->>Browser: Return current task state
```

### 接口与数据结构

The `Task` record stores status, requested GPU count, node ID, allocated GPU indices, and UTC timestamps. `TaskStatus` permits `QUEUED`, `RUNNING`, `COMPLETED`, and `CANCELED`.

### 关键算法 / 实现

The allocator selects a fitting node with the least remaining capacity, then node name. Allocation uses the lowest free indices on that node. GPU ownership is recomputed from running task rows instead of maintained in a second counter.

### 目录架构

Backend application code is in `core/app`, migrations and tests are in `core/migrations` and `core/tests`, frontend code is in `front/src`, and container definitions are in `deploy`.

### 异常与边界

Invalid transitions produce 409, invalid input produces 422, and missing task IDs produce 404. There is no authentication, multi-tenancy, priority, preemption, distributed scheduler, or real GPU execution.

## 测试与评估

Unit policy tests and MySQL integration tests cover allocation, task lifecycle, and concurrent submission. Frontend validation uses Vue TypeScript checking and a Vite production build.

### 验证状态

- Policy unit tests: 2 passed.
- MySQL integration suite, frontend build, Ruff, and complete delivery verification are run as part of implementation.

## 总结

The application uses transactional MySQL state with a small process-local scheduling service and a polling Vue dashboard. It is designed as a reproducible single-instance demonstration.
