## TLDR

The Vue 3 single-page dashboard shows cluster GPU capacity, GPU ownership, and a filterable task table. TanStack Vue Query owns server data and polls at three-second intervals, while local component state controls the submit dialog and status filter.

## 背景

### 前置条件

The UI is served by Nginx, which proxies `/api` requests to FastAPI.

### 现有问题与需求

Users need to inspect capacity and manage queued and running tasks from a browser.

### 目标

- Display summary counts and per-GPU allocations.
- Submit, complete, and cancel tasks.
- Refresh after mutations and poll changing server state.

## 设计概述

### 核心特性

- Typed Axios endpoint wrappers.
- Shared query invalidation for task, node, and summary data.
- Responsive cards for cluster and node status.

### 架构设计

```mermaid
flowchart LR
    Dashboard[DashboardView] --> Composables[Vue Query composables]
    Composables --> API[Axios API wrappers]
    API --> Backend[FastAPI through Nginx]
    Dashboard --> Components[Task and status components]
```

### 组件职责

| Component | Responsibility | Key interfaces |
| --- | --- | --- |
| `DashboardView` | Compose summary, node, and task sections | `useCluster`, `useTasks` |
| `TaskTable` | Display task rows and transition actions | `complete`, `cancel` events |
| `TaskSubmitDialog` | Validate and submit a task form | `submit` prop |
| `StatusTag` | Render task lifecycle state | `status` prop |

## 詳細設計

### 关键流程

Mutations call typed API functions and invalidate the task, node, and summary query keys on success. Queries poll every three seconds to reflect changes from the simulated executor.

### 目录架构

`front/src/api` wraps HTTP calls, `types` declares DTOs, `composables` owns Vue Query operations, `components` contains UI pieces, and `views` assembles the dashboard.

### 异常与边界

Backend query errors produce a visible connection alert. Mutation errors are shown as Element Plus messages.

## 测试与评估

`npm run build` runs `vue-tsc --noEmit` followed by a Vite production build. The current UI test script is present for future focused Vitest regressions.

### 验证状态

The production build is run as part of project verification.

## 总结

The frontend uses one server-state cache and lightweight local UI state to keep polling and post-mutation refresh behavior consistent.
