import random

CRITERIA = {
    "arrival": lambda o: (o.arrival, -o.priority, o.deadline),
    "priority": lambda o: (-o.priority, o.deadline, o.arrival),
    "deadline": lambda o: (o.deadline, -o.priority, o.arrival),
    "processing_time": lambda o: (o.proc_time, o.deadline, -o.priority),
    "profit": lambda o: (-o.profit, o.resource, o.deadline),
    "combined": lambda o: (-o.priority, o.deadline, o.arrival),
}


def insertion_sort(arr):
    for j in range(1, len(arr)):
        cur = arr[j]
        i = j - 1
        while i >= 0 and arr[i][0] > cur[0]:
            arr[i + 1] = arr[i]
            i -= 1
        arr[i + 1] = cur
    return arr


def _merge(left, right):
    res = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if left[i][0] <= right[j][0]:
            res.append(left[i])
            i += 1
        else:
            res.append(right[j])
            j += 1
    res.extend(left[i:])
    res.extend(right[j:])
    return res


def merge_sort(arr):
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    return _merge(left, right)


def quick_sort(arr):
    if len(arr) <= 1:
        return arr
    # پشته دستی برای جلوگیری از خطای عمق بازگشت روی داده زیاد
    stack = [(0, len(arr) - 1)]
    while stack:
        low, high = stack.pop()
        if low >= high:
            continue
        pivot = arr[random.randint(low, high)][0]
        lt = low
        i = low
        gt = high
        while i <= gt:
            if arr[i][0] < pivot:
                arr[lt], arr[i] = arr[i], arr[lt]
                lt += 1
                i += 1
            elif arr[i][0] > pivot:
                arr[i], arr[gt] = arr[gt], arr[i]
                gt -= 1
            else:
                i += 1
        if lt - low < high - gt:
            if gt + 1 < high:
                stack.append((gt + 1, high))
            if low < lt - 1:
                stack.append((low, lt - 1))
        else:
            if low < lt - 1:
                stack.append((low, lt - 1))
            if gt + 1 < high:
                stack.append((gt + 1, high))
    return arr


def sort_by_key(items, key_fn, algorithm="merge"):
    pairs = [(key_fn(x), x) for x in items]
    if algorithm == "insertion":
        sorted_pairs = insertion_sort(pairs)
    elif algorithm == "merge":
        sorted_pairs = merge_sort(pairs)
    elif algorithm == "quick":
        sorted_pairs = quick_sort(pairs)
    else:
        raise ValueError(f"Unknown algorithm: {algorithm}")
    return [x for _, x in sorted_pairs]


def sort_orders(orders, criterion="combined", algorithm="merge"):
    if criterion not in CRITERIA:
        raise ValueError(f"Unknown criterion: {criterion}")
    return sort_by_key(orders, CRITERIA[criterion], algorithm)