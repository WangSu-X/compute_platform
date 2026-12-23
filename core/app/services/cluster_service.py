from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Node, Task, TaskStatus
from app.scheduler.scheduler import scheduler


def get_nodes(session: Session) -> list[dict]:
    nodes = session.scalars(select(Node).order_by(Node.name)).all()
    capacities = scheduler.capacities(session, nodes)
    running = session.scalars(select(Task).where(Task.status == TaskStatus.RUNNING)).all()
    by_node: dict[int, dict[int, int]] = {node.id: {} for node in nodes}
    task_names = {task.id: task.name for task in running}
    for task in running:
        if task.node_id is not None:
            for index in task.gpu_indices or []:
                by_node[task.node_id][index] = task.id
    return [
        {
            "id": node.id,
            "name": node.name,
            "gpu_count": node.gpu_count,
            "used_gpu_count": len(capacity.used),
            "free_gpu_count": capacity.free_count,
            "gpus": [
                {"index": index, "task_id": by_node[node.id].get(index),
                 "task_name": task_names.get(by_node[node.id].get(index))}
                for index in range(node.gpu_count)
            ],
        }
        for node, capacity in zip(nodes, capacities, strict=True)
    ]


def get_summary(session: Session) -> dict:
    nodes = session.scalars(select(Node)).all()
    total_gpus = sum(node.gpu_count for node in nodes)
    used_gpus = sum(len(capacity.used) for capacity in scheduler.capacities(session, nodes))
    counts = {status.value: 0 for status in TaskStatus}
    for status, count in session.execute(select(Task.status, func.count()).group_by(Task.status)):
        counts[status.value] = count
    return {
        "total_gpu_count": total_gpus,
        "used_gpu_count": used_gpus,
        "free_gpu_count": total_gpus - used_gpus,
        "task_counts": counts,
    }
