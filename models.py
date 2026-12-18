import csv
import random

HEADERS = [
    "ID", "Arrival", "Priority", "Processing Time",
    "Deadline", "Resource", "Profit", "Destination"
]

CITIES = ["Tehran", "Mashhad", "Isfahan", "Shiraz", "Tabriz", "Kermanshah", "Karaj"]


class Order:
    def __init__(self, order_id, arrival, priority, proc_time, deadline, resource, profit, destination):
        self.order_id = str(order_id)
        self.arrival = int(arrival)
        self.priority = int(priority)
        self.proc_time = int(proc_time)
        self.deadline = int(deadline)
        self.resource = int(resource)
        self.profit = int(profit)
        self.destination = str(destination)

    def to_row(self):
        return [
            self.order_id,
            self.arrival,
            self.priority,
            self.proc_time,
            self.deadline,
            self.resource,
            self.profit,
            self.destination,
        ]

    def __repr__(self):
        return (
            f"{self.order_id} | arr={self.arrival} pri={self.priority} "
            f"proc={self.proc_time} dl={self.deadline} res={self.resource} "
            f"profit={self.profit} dest={self.destination}"
        )


def load_orders(path):
    orders = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if not row or not row.get("ID"):
                continue
            orders.append(Order(
                row["ID"].strip(),
                row["Arrival"].strip(),
                row["Priority"].strip(),
                row["Processing Time"].strip(),
                row["Deadline"].strip(),
                row["Resource"].strip(),
                row["Profit"].strip(),
                row["Destination"].strip(),
            ))
    return orders


def save_orders(orders, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        for order in orders:
            writer.writerow(order.to_row())


def generate_orders(n, seed=None):
    rng = random.Random(seed) if seed is not None else random
    orders = []
    for i in range(1, n + 1):
        arrival = rng.randint(0, max(10, n))
        priority = rng.randint(1, 5)
        proc_time = rng.randint(1, 10)
        deadline = rng.randint(proc_time, max(proc_time + 15, n * 4))
        resource = rng.randint(1, 15)
        profit = rng.randint(5, 100)
        dest = rng.choice(CITIES)
        orders.append(Order(f"ORD-{i}", arrival, priority, proc_time, deadline, resource, profit, dest))
    return orders