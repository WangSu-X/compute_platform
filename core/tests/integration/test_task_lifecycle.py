from sqlalchemy import select

from app.models import Node, Task, TaskStatus
from app.scheduler.scheduler import Scheduler
from app.services.task_service import TaskService


def test_submit_cancel_complete_and_reschedule(session):
    session.add_all([Node(name="node-a", gpu_count=4), Node(name="node-b", gpu_count=2)])
    session.commit()
    scheduler = Scheduler()
    service = TaskService(scheduler)

    large = service.submit(session, "large", 4, None)
    session.commit()
    small = service.submit(session, "small", 2, None)
    session.commit()
    waiting = service.submit(session, "waiting", 1, None)
    session.commit()
    assert (large.status, small.status, waiting.status) == (
        TaskStatus.RUNNING, TaskStatus.RUNNING, TaskStatus.QUEUED
    )
    assert large.node.name == "node-a"
    assert small.node.name == "node-b"
    assert len({(large.node_id, index) for index in large.gpu_indices} | {
        (small.node_id, index) for index in small.gpu_indices
    }) == 6

    session.commit()
    service.transition(session, large.id, TaskStatus.CANCELED)
    session.commit()
    session.refresh(waiting)
    assert waiting.status == TaskStatus.RUNNING
    assert waiting.node.name == "node-a"

    session.commit()
    service.transition(session, waiting.id, TaskStatus.COMPLETED)
    session.commit()
    session.refresh(waiting)
    assert waiting.finished_at is not None
    assert session.scalar(select(Task).where(Task.id == waiting.id)).status == TaskStatus.COMPLETED

