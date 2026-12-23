from datetime import UTC, datetime, timedelta

from sqlalchemy import update

from app.models import Node, Task, TaskStatus
from app.scheduler.scheduler import Scheduler
from app.services.task_service import TaskService


def test_due_task_completes_and_reschedules_queue(session):
    session.add_all([Node(name="node-a", gpu_count=4), Node(name="node-b", gpu_count=2)])
    session.commit()
    scheduler = Scheduler()
    service = TaskService(scheduler)

    running = service.submit(session, "timed", 4, 1)
    session.commit()
    queued = service.submit(session, "waiting", 3, None)
    session.commit()
    assert queued.status == TaskStatus.QUEUED

    session.execute(
        update(Task)
        .where(Task.id == running.id)
        .values(started_at=datetime.now(UTC).replace(tzinfo=None) - timedelta(seconds=2))
    )
    session.commit()
    scheduler.complete_due(session)
    session.refresh(running)
    session.refresh(queued)
    assert running.status == TaskStatus.COMPLETED
    assert running.finished_at is not None
    assert queued.status == TaskStatus.RUNNING
