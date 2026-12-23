# Mini AI Computing Platform — 实施计划

> 目标：交付一个可运行的 GPU 任务管理平台：Vue 3 前端 + Python 后端 + MySQL，
> 满足任务状态机、单节点调度、不超卖、资源释放与重调度、Web 全链路操作，
> 并附设计文档、测试与可复现运行方式。

## 1. 总体结论（先看这里）

- **后端**：FastAPI + SQLAlchemy 2.0 + Alembic + Pydantic v2，MySQL 8.0。
- **前端**：Vue 3 + TypeScript + Vite + Pinia + Vue Router + Element Plus + TanStack Vue Query + Axios。
- **调度算法**：**严格 FIFO 队列顺序 + Best Fit 选节点 + 保守回填（Backfill）**。
  借鉴 K8s Scheduler 的 Queue → Filter → Score 三段式、Slurm 的 backfill 思想，但实现保持小而直白。
- **并发正确性**：调度决策在单个 `asyncio.Lock` + MySQL 事务内完成；`tasks` 上用条件更新做状态迁移的幂等保护。单实例部署是明确前提，不引入分布式锁 / 消息队列。
- **执行方式**：模拟执行器。任务带可选 `duration_seconds`，由进程内定时循环自动置为 COMPLETED；同时保留“手动完成”接口，二者走同一条状态迁移路径。
- **交互**：前端轮询（3s）拉取任务与节点状态，不引入 WebSocket/SSE，降到最低复杂度。
- **代码原则**：遵守 `docs/spec/编码规范.md`——反对过度抽象、反对防御性编程滥用、命名表达业务语义、拒绝无效测试、控制 AI 生成的样板代码。

## 2. 参考的开源实现与取舍

| 来源 | 借鉴点 | 不做什么（明确裁剪） |
|------|--------|----------------------|
| Kubernetes Scheduler Framework | 调度拆成 Queue / Filter / Score 三个阶段，扩展点清晰 | 不做插件化、优先级抢占、污点容忍、亲和性 |
| Volcano / Kueue | 队列（Queue）与作业（Job）分离；FIFO + backfill 防止大任务饿死 | 不做 Gang Scheduling、配额（Quota）、多队列 |
| Slurm | `EASY` backfill 思想：后来的小任务可以插队，但不得推迟队首任务 | 不做优先级、时间预约、分区（Partition） |
| Nomad | 任务状态机 + 计划（Plan）与实际分配（Allocation）分离；节点心跳与状态展示 | 不做客户端 agent 上报，节点信息静态配置 |
| Ray / K8s 声明式模型 | 状态变更走单一入口（服务层），资源分配有明确归属 | 不做 CRD / 控制器模式 |

**为什么选 FIFO + Best Fit + 保守回填**

1. 规则简单、可解释、易测试，面试时能清楚说明每个决策。
2. Best Fit：选取“放得下且剩余 GPU 最少”的节点。以 4+2 集群为例，一个 2 卡任务优先落在 node-b，把 node-a 完整留给 4 卡任务，减少碎片。
3. 纯 FIFO 的缺点是队首 4 卡任务在 2 卡空闲时阻塞所有小任务；保守回填只允许“放入后剩余空闲仍满足队首需求”的小任务插队，既提升利用率又不饿死大任务。
4. 节点数很少（2 个），节点级选择用确定性排序（剩余最少 → 节点名）即可，不引入打分插件的复杂度。

## 3. 架构

```mermaid
flowchart LR
    Browser[Vue 3 SPA] -->|REST /api/v1| API[FastAPI Routers]
    API --> TaskService[TaskService]
    API --> ClusterService[ClusterService]
    TaskService --> Scheduler[Scheduler]
    Scheduler --> Executor[SimulatedExecutor 定时循环]
    TaskService --> Repo[Repositories / SQLAlchemy]
    Scheduler --> Repo
    Executor --> TaskService
    Repo --> MySQL[(MySQL 8)]
```

### 后端分层（`core/app/`）

| 层 | 目录 | 职责 |
|----|------|------|
| 接口层 | `api/v1/` | 路由、请求校验、HTTP 状态码映射：tasks.py、nodes.py、cluster.py、errors.py |
| 服务层 | `services/` | 业务编排与事务边界：task_service.py、cluster_service.py |
| 调度层 | `scheduler/` | 纯逻辑与调度入口：policy.py（Filter/Score/Backfill，纯函数）、scheduler.py（加锁、事务、落库） |
| 执行层 | `executor/` | simulated_executor.py：定时扫描到期任务、调用 TaskService.complete |
| 数据层 | `models/` `repositories/` | ORM 模型与查询封装 |
| 基础设施 | `config.py` `db.py` `main.py` | 配置、会话、应用装配与生命周期 |

### 前端结构（`front/src/`）

```
src/
├── api/            # http.ts(axios 实例)、tasks.ts、nodes.ts  — 接口封装，返回 typed DTO
├── types/          # Task / Node / ClusterSummary 类型定义
├── composables/    # useTasks.ts、useCluster.ts — TanStack Query 封装（查询键、轮询、mutation）
├── stores/         # Pinia：仅放 UI 状态（提交弹窗开关、筛选条件）；服务端状态交给 Vue Query
├── components/     # 展示与交互组件：StatusTag、GpuSlot、NodeCard、TaskTable、TaskSubmitDialog、ConfirmButton
├── views/          # DashboardView.vue（页面级，组合组件与 composable）
├── layouts/        # 顶栏 + 内容区布局
├── router/         # 路由表
└── styles/         # 全局样式与设计 token
```

> 状态分工原则：**服务端数据（任务、节点）由 Vue Query 管理**，刷新/轮询/缓存失效只在 composable 里写一次；Pinia 只存本地 UI 状态，避免两套状态源。

## 4. 数据模型（MySQL）

```
nodes
  id            BIGINT PK AUTO_INCREMENT
  name          VARCHAR(64) UNIQUE       -- node-a / node-b
  gpu_count     INT NOT NULL             -- 4 / 2

tasks
  id                BIGINT PK AUTO_INCREMENT
  name              VARCHAR(128) NOT NULL
  gpu_count         INT NOT NULL                 -- 1..max(node.gpu_count)
  duration_seconds  INT NULL                     -- 为空表示仅手动完成
  status            ENUM('QUEUED','RUNNING','COMPLETED','CANCELED') NOT NULL
  node_id           BIGINT NULL FK nodes.id      -- RUNNING 时非空
  gpu_indices       JSON NULL                    -- 如 [0,1]，RUNNING 时非空
  created_at        DATETIME(3) NOT NULL
  started_at        DATETIME(3) NULL
  finished_at       DATETIME(3) NULL
  INDEX idx_status_created (status, created_at, id)
```

- **GPU 分配**记录在 `tasks.gpu_indices`，节点空闲 GPU 通过“该节点所有 RUNNING 任务占用的 indices”实时推导，不单独维护冗余计数器，避免两处状态不一致。
- **不超卖保证**：任何分配都在事务内对涉及的 `nodes` 行执行 `SELECT ... FOR UPDATE`，再重新计算占用后写入。调度器持进程内锁只是减少无效锁竞争，数据库行锁才是正确性底线。
- **状态迁移**使用带原状态条件的 UPDATE（如 `WHERE id=? AND status='RUNNING'`），影响行数为 0 即视为已迁移，天然防止“cancel 与自动完成并发”造成的重复释放。

### 任务状态机

```
QUEUED ──调度成功──▶ RUNNING ──完成/超时──▶ COMPLETED
   │                    │
   └──取消──▶ CANCELED  └──取消──▶ CANCELED
```

- 合法迁移只有：QUEUED→RUNNING、QUEUED→CANCELED、RUNNING→COMPLETED、RUNNING→CANCELED。
- 任何释放资源（COMPLETED / CANCELED）之后，在同一临界区内触发一次调度，尝试启动等待中的任务。

## 5. 调度设计

```
schedule():
  lock + transaction:
    读取全部节点占用
    queue = 按 (created_at, id) 取所有 QUEUED 任务
    if queue 为空: return
    head = queue[0]
    # 1) 先尝试队首
    node = pick_node(head.gpu_count, free_map)        # Filter: free>=need; Score: free 最少 → name
    if node: assign(head, node); return schedule_next... (继续按同样规则处理后续)
    # 2) 队首放不下 → 保守回填
    for task in queue[1:]:
      node = pick_node(task.gpu_count, free_map)
      if node 且 放入后仍满足 head.gpu_count 可以被某节点满足:
          assign(task, node)
```

- `assign`：写入 `node_id`、`gpu_indices`（取该节点最小可用 indices）、`status=RUNNING`、`started_at`，`finish_at = started_at + duration_seconds`（由 `started_at` 与 `duration_seconds` 推导，不额外存列）。
- 队首是否可放下的判断：**存在任一节点 `free >= head.gpu_count`**。
- 回填判断：放入后，对每个节点重新算 `free'`，仍需满足“存在节点 `free' >= head.gpu_count`”。注意 head 自身所需节点不应被小任务破坏——因此回填只允许消耗“富余量超过 head 需求”的部分。以 4+2 为例：head=4 卡，node-a 空闲 3、node-b 空闲 2 时，2 卡任务若放在 node-a 会让其剩 1，队列首仍无法放下（node-b 2<4），所以回填不会发生；若 node-a 空闲 4，2 卡任务放 node-a 后剩 2，仍不满足 head 的 4 卡 → 不放；放 node-b 则可以（node-a 仍空闲 4）→ 允许。规则可一句话表述：**只有当 task 所选节点不是队首唯一可满足节点，或不影响任一可满足队首的节点容量时才允许回填**。落地为按节点逐个试放并检查条件即可。
- 并发调度触发点：提交任务、完成/取消任务、执行器定时循环、应用启动时 reconcile（恢复运行中任务的到期判断，并重跑一次调度）。

## 6. API 设计（`/api/v1`）

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/tasks` | 提交任务 `{name, gpu_count, duration_seconds?}`；校验 gpu_count ≤ 最大单节点 GPU 数；响应 201 返回任务（可能直接 RUNNING 或 QUEUED） |
| GET | `/tasks` | 列表，支持 `status` 筛选、分页；默认按创建时间倒序 |
| GET | `/tasks/{id}` | 详情 |
| POST | `/tasks/{id}/complete` | 手动完成（RUNNING→COMPLETED） |
| POST | `/tasks/{id}/cancel` | 取消（QUEUED/RUNNING→CANCELED），释放 GPU 并触发调度 |
| GET | `/nodes` | 节点列表：总 GPU、已用/空闲、每个 GPU 归属（空闲或 task_id） |
| GET | `/cluster/summary` | 汇总：总/已用/空闲 GPU、各状态任务数 |

错误统一为 `{"code": "...", "message": "..."}`：
- 404 资源不存在；422 参数校验失败；409 状态不允许（如对 COMPLETED 任务 cancel，或 complete QUEUED 任务）。
- 领域错误在服务层抛 `TaskNotFoundError / InvalidTransitionError / GpuCountTooLargeError`，在 `api/errors.py` 统一映射。

## 7. 前端页面设计

单页 Dashboard（`/`），三个区块：

1. **集群概览条**：总 GPU / 已用 / 空闲，任务各状态计数（来自 `summary`，用简单的数字卡片，不引图表库）。
2. **节点资源卡片**：每个节点一张卡，展示 `名称 + 已用/总数`，GPU 槽位（GpuSlot）显示空闲或被某任务占用（悬停显示任务名）。
3. **任务区**：
   - 顶部“提交任务”按钮 → `TaskSubmitDialog`（名称、GPU 数量选择器 1..4、模拟时长可选），提交成功后关闭并 invalidate 任务/节点/汇总查询。
   - 筛选：状态 Tab/下拉。
   - `TaskTable`：ID、名称、GPU 数、状态（StatusTag 颜色区分）、所在节点、GPU 编号、创建/开始/结束时间、操作（运行中：完成、取消；排队中：取消）。
   - 取消/完成用 `ConfirmButton`（Popconfirm）防误触；操作请求中按钮 loading。

数据刷新：`useTasks` / `useCluster` / `useNodes` 用 Vue Query `refetchInterval: 3000`，mutation 成功后 `invalidateQueries` 立即刷新。后端不可用时顶部显示错误提示条（ElMessage 或 alert 区域）。

## 8. 目录结构

```
compute_platform/
├── AGENTS.md                     # 给 AI 协作的约定：架构图、命令、规范入口、改动注意事项
├── README.md                     # 项目说明、快速启动、API 摘要、设计取舍
├── docs/
│   ├── spec/编码规范.md           # 从 xTokens 复制，作为本项目代码规范
│   └── design/
│       ├── 00-overview.md        # 总体设计（按 design_template.md 结构）
│       ├── 01-scheduler.md       # 调度算法、状态机、并发正确性、边界
│       ├── 02-backend.md         # 分层、数据模型、API 契约、执行器
│       └── 03-frontend.md        # 页面、组件、状态管理、交互
├── core/                          # 后端
│   ├── pyproject.toml             # uv/ruff/pytest 配置
│   ├── alembic.ini  migrations/
│   ├── app/
│   │   ├── main.py  config.py  db.py
│   │   ├── api/v1/  services/  scheduler/  executor/
│   │   ├── models/  repositories/  schemas/
│   │   └── errors.py
│   └── tests/
│       ├── unit/test_policy.py            # Filter/Score/Backfill 纯函数
│       ├── integration/test_task_lifecycle.py  # 真实 MySQL：提交→排队→调度→完成→释放→再调度
│       └── integration/test_concurrency.py     # 并发提交不超卖；cancel 与 complete 竞争只生效一次
├── front/
│   ├── package.json  vite.config.ts  tsconfig.json  .eslintrc / prettier
│   └── src/ ... (见第 3 节)
├── deploy/
│   └── docker-compose.yml         # mysql + backend + frontend(nginx)
└── Makefile                       # up / down / test / lint / dev
```

## 9. 测试策略（只写防真实回归的测试）

- **单元测试（调度纯函数，无 DB）**：
  - Filter：恰好放下 / 差 1 张放不下 / 跨节点需求（单任务 5 卡无节点可放，永远 QUEUED）。
  - Best Fit：4+2 集群 2 卡任务选 node-b；并列时按节点名。
  - 保守回填：队首 4 卡时小任务不应破坏队首可放下条件；允许不影响队首的插队。
- **集成测试（MySQL 8，pytest + 独立测试库，每个用例清表）**：
  - 提交 4 卡 → RUNNING node-a；再提交 2 卡 → RUNNING node-b；再提交 1 卡 → QUEUED；取消一个运行中任务 → 排队任务被调度。
  - 手动完成 → COMPLETED、finish_at 写入、资源释放；取消 QUEUED 不改节点占用。
  - 非法迁移返回 409。
  - 模拟执行器：`duration_seconds=0/1` 的任务在循环触发后自动完成并触发调度。
  - 并发：多线程同时提交 10 个 2 卡任务，总占用 ≤ 6，且每个 RUNNING 任务有唯一 GPU。
  - 重启恢复：startup reconcile 不重复分配、不丢失排队任务。
- **前端**：Vitest 覆盖 `useTasks` 的刷新/失效逻辑与 `TaskTable` 操作按钮显隐；不追求覆盖率。E2E 用 `docker compose` 手动走一遍提交→排队→取消→完成，作为交付验收。
- **验证手段**：`ruff check`、`pytest`、`vue-tsc --noEmit`、`npm run build`；README 中写清一键启动命令。

## 10. 任务拆解（Step 列表）

每一步都是可独立验证的增量：完成后跑对应测试/命令，通过再进入下一步。

### Step 0：项目初始化与规范落地
- [ ] 初始化 Git 仓库，创建 `docs/spec`、`docs/design`、`core`、`front`、`deploy` 目录
- [ ] 复制 `xTokens/docs/spec/编码规范.md` 到 `docs/spec/编码规范.md`
- [ ] 编写 `AGENTS.md`（架构、目录约定、常用命令、改调度必须跑的测试）
- [ ] 编写 `README.md` 骨架
- **验收**：目录结构与第 8 节一致；`git log` 使用 Conventional Commits

### Step 1：设计文档
- [ ] `docs/design/00-overview.md`（按 design_template 结构）
- [ ] `docs/design/01-scheduler.md`（FIFO + Best Fit + 保守回填、状态机、并发边界）
- [ ] `docs/design/02-backend.md`（分层、数据模型、API 契约、执行器）
- [ ] `docs/design/03-frontend.md`（页面、组件、状态管理、交互）
- **验收**：Mermaid 图可渲染；接口/类名与后续代码一致（实现后回填）

### Step 2：后端基础骨架
- [ ] `core/pyproject.toml`（fastapi、sqlalchemy、alembic、pymysql、pydantic-settings、ruff、pytest）
- [ ] `app/config.py`、`app/db.py`、`app/main.py`（lifespan 占位）
- [ ] `deploy/docker-compose.yml` 中的 MySQL 8 服务 + 健康检查
- **验收**：`uvicorn app.main:app` 启动成功，`GET /health` 返回 200

### Step 3：数据模型与迁移
- [ ] `models/node.py`、`models/task.py`（含 `TaskStatus` 枚举）
- [ ] Alembic 初始化与首个迁移（建表、索引、种子 node-a=4 / node-b=2）
- **验收**：`alembic upgrade head` 成功，表结构与第 4 节一致

### Step 4：调度策略纯函数（先写测试）
- [ ] `tests/unit/test_policy.py`：Filter、Best Fit、并列排序、保守回填（队首不被破坏 / 允许不影响的插队）、5 卡任务永远排队
- [ ] `scheduler/policy.py`：`pick_node`、`can_backfill` 等纯函数
- **验收**：`pytest tests/unit/test_policy.py` 全绿

### Step 5：任务服务与状态机
- [ ] `errors.py` 领域异常；`schemas/` 请求/响应模型
- [ ] `repositories/` 基础查询（节点、任务、占用 GPU 集合）
- [ ] `services/task_service.py`：submit / cancel / complete，条件更新保护合法迁移，完成后触发调度
- [ ] 集成测试 `test_task_lifecycle.py`：排队、直接运行、完成释放、取消释放、非法迁移
- **验收**：集成测试全绿（真实 MySQL 测试库）

### Step 6：调度器落库与并发正确性
- [ ] `scheduler/scheduler.py`：进程锁 + 事务 + `SELECT ... FOR UPDATE` 锁节点行，调用 policy 分配并落库
- [ ] `tests/integration/test_concurrency.py`：并发提交不超卖、GPU 不重复分配、cancel 与 complete 竞争只生效一次
- [ ] 启动 reconcile：重算到期任务、重跑一次调度
- **验收**：并发测试全绿，总占用 ≤ 节点容量

### Step 7：模拟执行器
- [ ] `executor/simulated_executor.py`：定时循环扫描 `RUNNING` 且到期任务，调用 `TaskService.complete`
- [ ] 测试：`duration_seconds` 到期自动完成并触发等待任务；无时长任务不会被自动完成
- **验收**：自动完成测试全绿；lifespan 中启停执行器

### Step 8：API 层
- [ ] `api/v1/tasks.py`、`nodes.py`、`cluster.py`、`errors.py`（异常映射为统一错误体）
- [ ] `services/cluster_service.py`：节点 GPU 槽位归属、集群汇总
- [ ] API 集成测试：提交/列表/筛选/分页/详情/完成/取消/节点/汇总、404/409/422
- **验收**：`pytest` 全绿；`ruff check` 通过；curl 走通全流程

### Step 9：前端脚手架与数据层
- [ ] Vite + Vue 3 + TS + Element Plus + Pinia + Vue Router + TanStack Vue Query + Axios
- [ ] `api/http.ts`、`api/tasks.ts`、`api/nodes.ts`、`types/`、`composables/useTasks.ts`、`useCluster.ts`（3s 轮询 + mutation 后 invalidate）
- [ ] `layouts/`、`router/`、`styles/`
- **验收**：`vue-tsc --noEmit` 通过，页面能拉到后端数据

### Step 10：前端页面与交互
- [ ] `views/DashboardView.vue`：集群概览条、节点资源卡片（GpuSlot、NodeCard）
- [ ] `components/TaskTable.vue`、`StatusTag.vue`、`TaskSubmitDialog.vue`、`ConfirmButton.vue`
- [ ] 提交、完成、取消操作 + loading + 错误提示；状态筛选
- [ ] Vitest：操作按钮显隐、提交/取消后缓存失效
- **验收**：浏览器完成提交→排队→取消→完成全流程，轮询自动刷新

### Step 11：部署与交付
- [ ] 后端 Dockerfile；前端多阶段构建 + nginx 托管并反代 `/api`
- [ ] `docker-compose.yml` 串起 mysql + backend + frontend；`Makefile`（up / down / test / lint / dev）
- [ ] 补充 README（快速启动、API 摘要、设计取舍、已知限制）
- [ ] 回填设计文档为最终实现状态；对照编码规范自查并清理多余抽象
- **验收**：`docker compose up` 后浏览器可访问并完成全链路操作；`pytest`、`ruff check`、`npm run build` 全部通过

## 11. 风险与边界

- **并发正确性**：所有写路径都通过 `Scheduler` 的临界区（锁 + 事务 + 行锁），不要在其他地方直接改 `tasks.status` 或分配 GPU。
- **单实例前提**：执行器与调度锁都在进程内；若未来多 worker，需要改为数据库行锁/独立调度进程，README 中注明。
- **时间精度**：`started_at` 与完成判断使用 UTC（`datetime.now(timezone.utc)`），MySQL 存 DATETIME(3) 统一 UTC。
- **边界输入**：`gpu_count <= 0`、超过最大节点 GPU（5、100）→ 422/业务错误；`name` 去空白后非空、≤128 字符；`duration_seconds` 为 0 或负数 → 422（手动完成传空）。
- **已知限制（写入设计文档）**：无鉴权、无多租户、节点静态配置、无真实 GPU 执行、无优先级/抢占。
- **AI 协作方式**：先写测试再实现；每个里程碑跑完整测试并检查 diff 是否引入不必要抽象；AGENTS.md 中记录“改调度必须同时跑哪些测试”。
