from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import select

from app.errors import InvalidTransitionError
from app.models import Node, Task, TaskStatus
from app.scheduler.scheduler import Scheduler
from app.services.task_service import TaskService


def test_concurrent_submissions_do_not_oversell(session_factory):
    with session_factory() as session:
        session.add_all([Node(name="node-a", gpu_count=4), Node(name="node-b", gpu_count=2)])
        session.commit()
    service = TaskService(Scheduler())

    def submit(index: int) -> int:
        with session_factory() as session:
            return service.submit(session, f"task-{index}", 2, None).id

    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(submit, range(10)))
    with session_factory() as session:
        running = session.scalars(select(Task).where(Task.status == TaskStatus.RUNNING)).all()
        allocated = [
            (task.node_id, index)
            for task in running
            for index in task.gpu_indices
        ]
        assert sum(task.gpu_count for task in running) <= 6
        assert len(allocated) == len(set(allocated))


def test_cancel_and_complete_race_has_one_winner(session_factory):
    with session_factory() as session:
        session.add_all([Node(name="node-a", gpu_count=4), Node(name="node-b", gpu_count=2)])
        session.commit()
    scheduler = Scheduler()
    service = TaskService(scheduler)
    with session_factory() as session:
        task_id = service.submit(session, "race", 1, None).id

    def transition(target: TaskStatus) -> str:
        with session_factory() as session:
            try:
                return service.transition(session, task_id, target).status.value
            except InvalidTransitionError:
                return "CONFLICT"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(transition, [TaskStatus.COMPLETED, TaskStatus.CANCELED]))
    assert outcomes.count("CONFLICT") == 1
    assert sum(outcome in (TaskStatus.COMPLETED.value, TaskStatus.CANCELED.value) for outcome in outcomes) == 1
