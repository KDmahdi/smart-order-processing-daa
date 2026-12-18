from sorting import sort_by_key


def _heap_push(heap, item):
    heap.append(item)
    i = len(heap) - 1
    while i > 0:
        parent = (i - 1) // 2
        if heap[i][0] > heap[parent][0]:
            heap[i], heap[parent] = heap[parent], heap[i]
            i = parent
        else:
            break


def _heap_pop(heap):
    top = heap[0]
    last = heap.pop()
    if heap:
        heap[0] = last
        i = 0
        n = len(heap)
        while True:
            left = 2 * i + 1
            right = 2 * i + 2
            largest = i
            if left < n and heap[left][0] > heap[largest][0]:
                largest = left
            if right < n and heap[right][0] > heap[largest][0]:
                largest = right
            if largest == i:
                break
            heap[i], heap[largest] = heap[largest], heap[i]
            i = largest
    return top


def _build_schedule(ordered):
    time = 0
    schedule = []
    on_time_orders = []
    late_orders = []

    for order in ordered:
        start = time
        finish = time + order.proc_time
        on_time = finish <= order.deadline
        schedule.append({
            "order": order,
            "start": start,
            "finish": finish,
            "on_time": on_time,
        })
        if on_time:
            on_time_orders.append(order)
        else:
            late_orders.append(order)
        time = finish

    return {
        "schedule": schedule,
        "on_time_orders": on_time_orders,
        "late_orders": late_orders,
        "on_time_count": len(on_time_orders),
        "late_count": len(late_orders),
    }


def schedule_moore_hodgson(orders, sort_algo="merge"):
    ranked = sort_by_key(orders, lambda o: (o.deadline, o.proc_time, o.arrival), algorithm=sort_algo)
    heap = []
    late = []
    current_time = 0

    for idx, order in enumerate(ranked):
        if order.proc_time > order.deadline:
            late.append(order)
            continue
        _heap_push(heap, (order.proc_time, idx, order))
        current_time += order.proc_time
        if current_time > order.deadline:
            _, _, dropped = _heap_pop(heap)
            current_time -= dropped.proc_time
            late.append(dropped)

    on_time = sort_by_key(
        [item[2] for item in heap],
        lambda o: (o.deadline, o.proc_time, o.arrival),
        algorithm=sort_algo,
    )
    return _build_schedule(on_time + late)


def schedule_by_arrival(orders, sort_algo="merge"):
    ordered = sort_by_key(orders, lambda o: (o.arrival, o.deadline, o.proc_time), algorithm=sort_algo)
    return _build_schedule(ordered)


def schedule_by_deadline(orders, sort_algo="merge"):
    ordered = sort_by_key(orders, lambda o: (o.deadline, o.proc_time, o.arrival), algorithm=sort_algo)
    return _build_schedule(ordered)


def format_schedule(result):
    lines = []
    for row in result["schedule"]:
        o = row["order"]
        status = "ON TIME" if row["on_time"] else "LATE"
        lines.append(
            f"  {o.order_id:>6} | {row['start']:>3} -> {row['finish']:<3} | "
            f"proc={o.proc_time} dl={o.deadline:<3} | {status}"
        )
    lines.append(f"به‌موقع: {result['on_time_count']} | با تأخیر: {result['late_count']}")
    return "\n".join(lines)