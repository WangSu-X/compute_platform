from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.db import get_session
from app.errors import TaskNotFoundError
from app.models import Task, TaskStatus
from app.schemas.tasks import TaskCreate, TaskPage, TaskRead
from app.services.task_service import task_service

router = APIRouter(prefix="/tasks", tags=["tasks"])


def serialize(task: Task) -> TaskRead:
    return TaskRead(
        id=task.id,
        name=task.name,
        gpu_count=task.gpu_count,
        duration_seconds=task.duration_seconds,
        status=task.status,
        node_id=task.node_id,
        node_name=task.node.name if task.node else None,
        gpu_indices=task.gpu_indices,
        created_at=task.created_at,
        started_at=task.started_at,
        finished_at=task.finished_at,
    )


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, session: Session = Depends(get_session)) -> TaskRead:
    return serialize(task_service.submit(session, payload.name, payload.gpu_count, payload.duration_seconds))


@router.get("", response_model=TaskPage)
def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    session: Session = Depends(get_session),
) -> TaskPage:
    statement = select(Task).options(joinedload(Task.node))
    count_statement = select(func.count()).select_from(Task)
    if status_filter:
        statement = statement.where(Task.status == status_filter)
        count_statement = count_statement.where(Task.status == status_filter)
    tasks = session.scalars(
        statement.order_by(Task.created_at.desc(), Task.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return TaskPage(items=[serialize(task) for task in tasks], total=session.scalar(count_statement) or 0,
                    page=page, page_size=page_size)


@router.get("/{task_id}", response_model=TaskRead)
def get_task(task_id: int, session: Session = Depends(get_session)) -> TaskRead:
    task = session.scalar(select(Task).options(joinedload(Task.node)).where(Task.id == task_id))
    if task is None:
        raise TaskNotFoundError(f"task {task_id} was not found")
    return serialize(task)


@router.post("/{task_id}/complete", response_model=TaskRead)
def complete_task(task_id: int, session: Session = Depends(get_session)) -> TaskRead:
    return serialize(task_service.transition(session, task_id, TaskStatus.COMPLETED))


@router.post("/{task_id}/cancel", response_model=TaskRead)
def cancel_task(task_id: int, session: Session = Depends(get_session)) -> TaskRead:
    return serialize(task_service.transition(session, task_id, TaskStatus.CANCELED))
