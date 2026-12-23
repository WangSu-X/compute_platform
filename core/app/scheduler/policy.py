from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass(frozen=True)
class NodeCapacity:
    name: str
    total: int
    used: frozenset[int]
    release_times: dict[int, datetime | None] = field(default_factory=dict)

    @property
    def free_indices(self) -> list[int]:
        return [index for index in range(self.total) if index not in self.used]

    @property
    def free_count(self) -> int:
        return self.total - len(self.used)


def pick_node(gpu_count: int, nodes: list[NodeCapacity]) -> NodeCapacity | None:
    candidates = [node for node in nodes if node.free_count >= gpu_count]
    return min(candidates, key=lambda node: (node.free_count - gpu_count, node.name), default=None)


def can_backfill(
    gpu_count: int,
    duration_seconds: int | None,
    head_gpu_count: int,
    nodes: list[NodeCapacity],
    now: datetime,
) -> bool:
    if duration_seconds is None:
        return False
    node = pick_node(gpu_count, nodes)
    if node is None:
        return False
    head_start = earliest_fit(head_gpu_count, nodes, now)
    if head_start is None:
        return False

    task_finish = now + timedelta(seconds=duration_seconds)
    gpu_indices = node.free_indices[:gpu_count]
    capacities_after = [
        NodeCapacity(
            capacity.name,
            capacity.total,
            capacity.used | (set(gpu_indices) if capacity.name == node.name else set()),
            capacity.release_times
            | ({index: task_finish for index in gpu_indices} if capacity.name == node.name else {}),
        )
        for capacity in nodes
    ]
    head_start_after = earliest_fit(head_gpu_count, capacities_after, now)
    return head_start_after is not None and head_start_after <= head_start


def earliest_fit(gpu_count: int, nodes: list[NodeCapacity], now: datetime) -> datetime | None:
    starts: list[datetime] = []
    for node in nodes:
        free_count = node.free_count
        if free_count >= gpu_count:
            return now
        release_events = sorted(
            release_at for release_at in node.release_times.values() if release_at is not None
        )
        for release_at in release_events:
            free_count += 1
            if free_count >= gpu_count:
                starts.append(release_at)
                break
    return min(starts, default=None)
