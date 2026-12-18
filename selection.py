from sorting import sort_by_key


def _format_dp_table(dp, orders, capacity):
    lines = ["جدول DP (سطر=سفارش، ستون=ظرفیت):"]
    header = "       " + "".join(f"{w:4d}" for w in range(capacity + 1))
    lines.append(header)
    lines.append(f"{'0':>6} " + "".join(f"{val:4d}" for val in dp[0]))
    for i in range(1, len(orders) + 1):
        label = orders[i - 1].order_id[:6]
        lines.append(f"{label:>6} " + "".join(f"{val:4d}" for val in dp[i]))
    return lines


def knapsack_dp(orders, capacity, show_steps=False):
    if capacity < 0:
        raise ValueError("capacity must be non-negative")

    n = len(orders)
    dp = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        res = orders[i - 1].resource
        prof = orders[i - 1].profit
        prev = dp[i - 1]
        curr = dp[i]
        for w in range(capacity + 1):
            curr[w] = prev[w]
            if res <= w:
                cand = prof + prev[w - res]
                if cand > curr[w]:
                    curr[w] = cand

    selected = []
    steps = []
    if show_steps and n <= 20 and capacity <= 25:
        steps.extend(_format_dp_table(dp, orders, capacity))
        steps.append("مراحل برگشت و تصمیم‌گیری:")

    w = capacity
    for i in range(n, 0, -1):
        order = orders[i - 1]
        if dp[i][w] != dp[i - 1][w]:
            if show_steps:
                take_val = order.profit + dp[i - 1][w - order.resource]
                skip_val = dp[i - 1][w]
                steps.append(
                    f"  انتخاب {order.order_id} (منبع={order.resource}, سود={order.profit}) | "
                    f"ظرفیت {w} -> {w - order.resource} (با={take_val}، بدون={skip_val})"
                )
            selected.append(order)
            w -= order.resource
        elif show_steps:
            if order.resource > w:
                reason = f"جا نمی‌شود ({order.resource} > {w})"
            else:
                take_val = order.profit + dp[i - 1][w - order.resource]
                reason = f"بدون آن بهتر/مساوی است ({dp[i - 1][w]} >= {take_val})"
            steps.append(f"  حذف {order.order_id} | ظرفیت={w} | {reason}")

    selected.reverse()
    total_profit = dp[n][capacity]
    total_resource = sum(o.resource for o in selected)

    return {
        "selected": selected,
        "profit": total_profit,
        "resource": total_resource,
        "steps": steps,
    }


def _ratio_key(order):
    if order.resource == 0:
        if order.profit > 0:
            return (-float("inf"), 0, -order.profit)
        return (0.0, 0, -order.profit)
    return (-order.profit / order.resource, order.resource, -order.profit)


def greedy_select(orders, capacity, sort_algo="merge", show_steps=False):
    if capacity < 0:
        raise ValueError("capacity must be non-negative")

    ranked = sort_by_key(orders, _ratio_key, algorithm=sort_algo)
    selected = []
    steps = []
    used = 0
    total_profit = 0

    for order in ranked:
        if order.profit <= 0:
            if show_steps:
                steps.append(f"  رد {order.order_id} (سود={order.profit})")
            continue
        ratio_str = (
            "inf"
            if order.resource == 0
            else f"{order.profit / order.resource:.2f}"
        )
        if used + order.resource <= capacity:
            selected.append(order)
            used += order.resource
            total_profit += order.profit
            if show_steps:
                steps.append(
                    f"  انتخاب {order.order_id} (نسبت={ratio_str}, منبع={order.resource}, سود={order.profit}) | مصرف={used}/{capacity}"
                )
        elif show_steps:
            steps.append(
                f"  رد {order.order_id} (نسبت={ratio_str}, منبع={order.resource}) | جا نمی‌شود ({used}+{order.resource} > {capacity})"
            )

    return {
        "selected": selected,
        "profit": total_profit,
        "resource": used,
        "steps": steps,
    }