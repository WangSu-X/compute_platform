from datetime import datetime, timedelta

from app.scheduler.policy import NodeCapacity, can_backfill, pick_node


def test_best_fit_preserves_large_node_and_breaks_ties_by_name():
    nodes = [NodeCapacity("node-a", 4, frozenset()), NodeCapacity("node-b", 2, frozenset())]
    assert pick_node(2, nodes).name == "node-b"
    assert pick_node(1, [nodes[0], NodeCapacity("node-c", 4, frozenset())]).name == "node-a"


def test_filter_and_backfill_preserve_head_capacity():
    nodes = [NodeCapacity("node-a", 4, frozenset({1})), NodeCapacity("node-b", 2, frozenset())]
    assert pick_node(4, nodes) is None
    assert not can_backfill(2, 5, 4, nodes, datetime(2026, 1, 1))


def test_backfill_must_finish_without_delaying_head_release():
    now = datetime(2026, 1, 1)
    node = NodeCapacity(
        "node-a",
        4,
        frozenset({0, 1}),
        {0: now + timedelta(seconds=10), 1: now + timedelta(seconds=10)},
    )
    assert can_backfill(1, 5, 4, [node], now)
    assert not can_backfill(1, 15, 4, [node], now)
