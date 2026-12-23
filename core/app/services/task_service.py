from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from app.errors import GpuCountTooLargeError, InvalidTransitionError, TaskNotFoundError
from app.models import Node, Task, TaskStatus
from app.scheduler.scheduler import Scheduler, scheduler


class TaskService:
    def __init__(self, scheduler: Scheduler) -> None:
        self.scheduler = scheduler

    def submit(self, session: Session, name: str, gpu_count: int, duration_seconds: int | None) -> Task:
        with self.scheduler.lock, session.begin():
            maximum = session.scalar(select(func.max(Node.gpu_count))) or 0
            if gpu_count > maximum:
                raise GpuCountTooLargeError(f"gpu_count must be at most {maximum}")
            task = Task(
                name=name,
                gpu_count=gpu_count,
                duration_seconds=duration_seconds,
                status=TaskStatus.QUEUED,
                created_at=datetime.now(UTC).replace(tzinfo=None),
            )
            session.add(task)
            session.flush()
            self.scheduler.schedule_locked(session)
            session.flush()
            session.refresh(task)
            return task

    def transition(self, session: Session, task_id: int, target: TaskStatus) -> Task:
        with self.scheduler.lock, session.begin():
            task = session.scalar(select(Task).options(joinedload(Task.node)).where(Task.id == task_id))
            if task is None:
                raise TaskNotFoundError(f"task {task_id} was not found")
            allowed = (
                task.status == TaskStatus.RUNNING
                if target == TaskStatus.COMPLETED
                else task.status in (TaskStatus.QUEUED, TaskStatus.RUNNING)
            )
            if not allowed:
                raise InvalidTransitionError(f"cannot {target.value.lower()} a {task.status.value.lower()} task")
            previous = task.status
            result = session.execute(
                update(Task)
                .where(Task.id == task_id, Task.status == previous)
                .values(status=target, finished_at=datetime.now(UTC).replace(tzinfo=None))
            )
            if result.rowcount != 1:
                raise InvalidTransitionError("task status changed concurrently")
            session.expire(task)
            session.refresh(task)
            if previous == TaskStatus.RUNNING:
                self.scheduler.schedule_locked(session)
                session.refresh(task)
            return task


task_service = TaskService(scheduler)
