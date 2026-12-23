## TLDR

The scheduler stores each allocation on its task and derives current node usage from running tasks. It selects a fitting node with Best Fit and deterministic name ordering. Node rows are locked inside the transaction, with an in-process lock serializing local scheduling decisions.

## 背景

### 前置条件

One API process coordinates two statically seeded nodes. Allocations require a task's entire GPU request to fit on one node.

### 现有问题与需求

Concurrent submissions and releases must not assign the same GPU twice or exceed node capacity.

### 目标

- Preserve FIFO queue order when the head task is placeable.
- Select node capacity deterministically.
- Recompute usage from current running allocations.
- Trigger scheduling after resources are released.

## 设计概述

### 核心特性

- `pick_node` implements fit filtering and remaining-capacity scoring.
- `can_backfill` preserves the queue head's earliest feasible start using known task completion times.
- Allocation and lifecycle changes execute while holding node-row locks.

### 架构设计

```mermaid
flowchart LR
    Queue[Tasks ordered by created_at and id] --> Policy[Filter and Best Fit]
    Policy --> Allocation[Assign lowest free GPU indices]
    Running[Running task allocations] --> Capacity[Derived node capacity]
    Capacity --> Policy
    Allocation --> Database[(MySQL transaction)]
```

### 组件职责

| Component | Responsibility | Key interfaces |
| --- | --- | --- |
| `NodeCapacity` | Represent node capacity and used indices | `free_indices`, `free_count` |
| Policy functions | Pure placement decisions | `pick_node`, `can_backfill` |
| `Scheduler` | Lock, query, and persist allocations | `schedule_locked`, `reconcile` |
| `TaskService` | Transition state and trigger rescheduling | `submit`, `transition` |

## 詳細設計

### 关键流程

```mermaid
sequenceDiagram
    TaskService->>Scheduler: schedule_locked(session)
    Scheduler->>Database: SELECT nodes FOR UPDATE
    Scheduler->>Database: Read running allocations and FIFO queue
    Scheduler->>Policy: Pick node for queue head
    Policy-->>Scheduler: Best Fit node or no fit
    Scheduler->>Database: Persist task node and GPU indices
```

### 接口与数据结构

`NodeCapacity` is immutable and holds node name, total GPU count, and a frozen set of used indices. `Scheduler` owns an `RLock` shared with the task service.

### 关键算法 / 实现

Candidates must have at least the requested free GPU count. The selected node minimizes remaining free GPUs after placement, with node name as a stable tie-breaker. The allocator then records the lowest available GPU indices. When the head cannot fit, the scheduler estimates its earliest feasible start from running tasks with known completion times. A timed backfill candidate is accepted only if adding its expected completion to the node timeline does not move that start later. Tasks without a duration are not backfilled.

### 异常与边界

A request larger than the largest node is rejected. A request that can never fit remains queued. The estimate assumes configured task durations are accurate. Tasks without a duration do not provide a predictable release time.

## 测试与评估

Unit tests cover Best Fit, tie-breaking, filter behavior, and conservative capacity preservation. Integration tests cover task lifecycle and concurrent submission against MySQL.

### 验证状态

Policy tests pass. The integration test suite is executed against a dedicated MySQL test database.

## 总结

The scheduler favors understandable, deterministic decisions and derives GPU ownership from the authoritative running task records.
