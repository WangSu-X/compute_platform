from datetime import UTC, datetime, timedelta
from threading import RLock

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Node, Task, TaskStatus
from app.scheduler.policy import NodeCapacity, can_backfill, pick_node


class Scheduler:
    def __init__(self) -> None:
        self.lock = RLock()

    def schedule(self, session: Session) -> None:
        with self.lock, session.begin():
            self.schedule_locked(session)

    def schedule_locked(self, session: Session) -> None:
        nodes = list(session.scalars(select(Node).order_by(Node.name).with_for_update()))
        queued = list(
            session.scalars(
                select(Task)
                .where(Task.status == TaskStatus.QUEUED)
                .order_by(Task.created_at, Task.id)
            )
        )
        capacities = self.capacities(session, nodes)
        while queued:
            head = queued.pop(0)
            node = pick_node(head.gpu_count, capacities)
            if node:
                self.assign(session, head, node, capacities)
                continue
            candidates = [head, *queued]
            for task in candidates[1:]:
                if can_backfill(
                    task.gpu_count,
                    task.duration_seconds,
                    head.gpu_count,
                    capacities,
                    datetime.now(UTC).replace(tzinfo=None),
                ):
                    node = pick_node(task.gpu_count, capacities)
                    self.assign(session, task, node, capacities)
                    queued.remove(task)
            return

    @staticmethod
    def capacities(session: Session, nodes: list[Node]) -> list[NodeCapacity]:
        running = session.scalars(select(Task).where(Task.status == TaskStatus.RUNNING)).all()
        used_by_node: dict[int, set[int]] = {node.id: set() for node in nodes}
        releases_by_node: dict[int, dict[int, datetime | None]] = {node.id: {} for node in nodes}
        for task in running:
            if task.node_id is not None:
                used_by_node[task.node_id].update(task.gpu_indices or [])
                release_at = (
                    task.started_at + timedelta(seconds=task.duration_seconds)
                    if task.started_at is not None and task.duration_seconds is not None
                    else None
                )
                releases_by_node[task.node_id].update(
                    {index: release_at for index in task.gpu_indices or []}
                )
        return [
            NodeCapacity(
                node.name,
                node.gpu_count,
                frozenset(used_by_node[node.id]),
                releases_by_node[node.id],
            )
            for node in nodes
        ]

    @staticmethod
    def assign(
        session: Session,
        task: Task,
        capacity: NodeCapacity,
        capacities: list[NodeCapacity],
    ) -> None:
        node = session.scalar(select(Node).where(Node.name == capacity.name))
        free_indices = capacity.free_indices[: task.gpu_count]
        task.status = TaskStatus.RUNNING
        task.node_id = node.id
        task.gpu_indices = free_indices
        task.started_at = datetime.now(UTC).replace(tzinfo=None)
        release_times = capacity.release_times | {
            index: task.started_at + timedelta(seconds=task.duration_seconds)
            if task.duration_seconds is not None
            else None
            for index in free_indices
        }
        updated = NodeCapacity(
            capacity.name,
            capacity.total,
            frozenset(capacity.used | set(free_indices)),
            release_times,
        )
        capacities[capacities.index(capacity)] = updated

    def reconcile(self, session: Session) -> None:
        with self.lock, session.begin():
            self.complete_due_locked(session)
            self.schedule_locked(session)

    def complete_due(self, session: Session) -> None:
        with self.lock, session.begin():
            changed = self.complete_due_locked(session)
            if changed:
                self.schedule_locked(session)

    @staticmethod
    def complete_due_locked(session: Session) -> bool:
        now = datetime.now(UTC).replace(tzinfo=None)
        tasks = session.scalars(
            select(Task).where(
                Task.status == TaskStatus.RUNNING,
                Task.duration_seconds.is_not(None),
            )
        ).all()
        changed = False
        for task in tasks:
            if task.started_at is None or task.duration_seconds is None:
                continue
            if (now - task.started_at).total_seconds() < task.duration_seconds:
                continue
            task.status = TaskStatus.COMPLETED
            task.finished_at = now
            changed = True
        return changed


scheduler = Scheduler()
