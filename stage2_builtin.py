import heapq
import zlib
from collections import Counter

from scheduling import _build_schedule
from selection import _ratio_key
from sorting import CRITERIA


def sort_orders_builtin(orders, criterion="combined"):
    if criterion not in CRITERIA:
        raise ValueError(f"Unknown criterion: {criterion}")
    return sorted(orders, key=CRITERIA[criterion])


def knapsack_builtin(orders, capacity):
    if capacity < 0:
        raise ValueError("capacity must be non-negative")

    dp = [0] * (capacity + 1)
    chosen = [None] * (capacity + 1)

    for i, order in enumerate(orders):
        res = order.resource
        prof = order.profit
        if res > capacity:
            continue
        for w in range(capacity, res - 1, -1):
            cand = dp[w - res] + prof
            if cand > dp[w]:
                dp[w] = cand
                chosen[w] = (i, chosen[w - res])

    selected_idx = []
    node = chosen[capacity]
    while node is not None:
        idx, node = node
        selected_idx.append(idx)
    selected_idx.reverse()

    selected = [orders[i] for i in selected_idx]
    return {
        "selected": selected,
        "profit": dp[capacity],
        "resource": sum(o.resource for o in selected),
    }


def greedy_select_builtin(orders, capacity):
    if capacity < 0:
        raise ValueError("capacity must be non-negative")

    ranked = sorted(orders, key=_ratio_key)
    selected = []
    used = 0
    total_profit = 0

    for order in ranked:
        if order.profit <= 0:
            continue
        if used + order.resource <= capacity:
            selected.append(order)
            used += order.resource
            total_profit += order.profit

    return {
        "selected": selected,
        "profit": total_profit,
        "resource": used,
    }


def schedule_moore_hodgson_builtin(orders):
    ranked = sorted(orders, key=lambda o: (o.deadline, o.proc_time, o.arrival))
    heap = []
    late = []
    current_time = 0

    for idx, order in enumerate(ranked):
        if order.proc_time > order.deadline:
            late.append(order)
            continue
        # منفی گذاشتیم چون heapq در پایتون کمینه است
        heapq.heappush(heap, (-order.proc_time, idx, order))
        current_time += order.proc_time
        if current_time > order.deadline:
            _, _, dropped = heapq.heappop(heap)
            current_time -= dropped.proc_time
            late.append(dropped)

    on_time = sorted(
        (item[2] for item in heap),
        key=lambda o: (o.deadline, o.proc_time, o.arrival),
    )
    return _build_schedule(on_time + late)


def schedule_by_arrival_builtin(orders):
    return _build_schedule(sorted(orders, key=lambda o: (o.arrival, o.deadline, o.proc_time)))


def schedule_by_deadline_builtin(orders):
    return _build_schedule(sorted(orders, key=lambda o: (o.deadline, o.proc_time, o.arrival)))


def compress_builtin(text):
    raw = text.encode("utf-8")
    if not raw:
        return {
            "blob": b"",
            "freqs": {},
            "original_bytes": 0,
            "total_bytes": 0,
            "reduction_pct": 0.0,
        }
    compressed = zlib.compress(raw)
    reduction_pct = (1 - len(compressed) / len(raw)) * 100
    return {
        "blob": compressed,
        "freqs": dict(Counter(text)),
        "original_bytes": len(raw),
        "total_bytes": len(compressed),
        "reduction_pct": reduction_pct,
    }


def decompress_builtin(blob):
    if not blob:
        return ""
    return zlib.decompress(blob).decode("utf-8")