import os
import time

from huffman import (
    huffman_decode,
    huffman_encode,
    load_compressed,
    save_compressed,
)
from models import Order, generate_orders, load_orders, save_orders
from scheduling import (
    format_schedule,
    schedule_by_arrival,
    schedule_by_deadline,
    schedule_moore_hodgson,
)
from selection import greedy_select, knapsack_dp
from sorting import CRITERIA, sort_orders
import stage2_builtin as s2

DATA_DIR = "data"
REPORT_PATH = os.path.join(DATA_DIR, "report.txt")
COMPRESSED_PATH = os.path.join(DATA_DIR, "report_compressed.bin")


def ask_int(prompt, default, min_val=0):
    raw = input(f"{prompt} [پیش‌فرض {default}]: ").strip()
    if not raw:
        return default
    try:
        val = int(raw)
    except ValueError:
        print("عدد نامعتبر بود؛ مقدار پیش‌فرض استفاده شد.")
        return default
    if val < min_val:
        print(f"عدد باید حداقل {min_val} باشد؛ مقدار پیش‌فرض استفاده شد.")
        return default
    return val


def pick_criterion():
    keys = list(CRITERIA.keys())
    print("\nمعیار مرتب‌سازی:")
    for i, key in enumerate(keys, 1):
        print(f"  {i}. {key}")
    choice = ask_int("انتخاب معیار", 6, min_val=1)
    if choice > len(keys):
        return "combined"
    return keys[choice - 1]


def pick_sort_algo():
    algos = ["insertion", "merge", "quick"]
    print("\nالگوریتم مرتب‌سازی:")
    for i, name in enumerate(algos, 1):
        print(f"  {i}. {name}")
    choice = ask_int("انتخاب الگوریتم", 2, min_val=1)
    if choice > len(algos):
        return "merge"
    return algos[choice - 1]


def build_body_text(orders, sorted_orders, criterion, sort_algo, capacity, dp_res, greedy_res, sched_mh, sched_edf, sched_arr):
    lines = []
    lines.append("=== گزارش پردازش و توزیع سفارش‌ها ===")
    lines.append(f"تعداد کل سفارش‌ها: {len(orders)} | ظرفیت منابع (W): {capacity}")
    lines.append(f"معیار مرتب‌سازی: {criterion} | الگوریتم: {sort_algo}")
    lines.append("")

    lines.append("--- قسمت ۱: سفارش‌های مرتب‌شده ---")
    for o in sorted_orders:
        lines.append(f"  {o}")
    lines.append("")

    lines.append("--- قسمت ۲: انتخاب سفارش‌ها ---")
    dp_ids = [o.order_id for o in dp_res["selected"]]
    greedy_ids = [o.order_id for o in greedy_res["selected"]]
    lines.append(f"DP (بهینه) : سود={dp_res['profit']} | منبع={dp_res['resource']}/{capacity} | سفارش‌ها={dp_ids}")
    lines.append(f"حریصانه    : سود={greedy_res['profit']} | منبع={greedy_res['resource']}/{capacity} | سفارش‌ها={greedy_ids}")
    if dp_res["steps"]:
        lines.append("")
        lines.extend(dp_res["steps"])
    lines.append("")

    lines.append("--- قسمت ۳: زمان‌بندی سفارش‌های منتخب ---")
    lines.append("Moore-Hodgson (روش اصلی):")
    lines.append(format_schedule(sched_mh))
    lines.append("")
    lines.append(f"مقایسه تعداد به‌موقع -> Moore-Hodgson: {sched_mh['on_time_count']} | EDF: {sched_edf['on_time_count']} | Arrival: {sched_arr['on_time_count']}")
    return "\n".join(lines)


def run_pipeline():
    os.makedirs(DATA_DIR, exist_ok=True)
    path = input("مسیر فایل ورودی [پیش‌فرض data/orders.csv]: ").strip() or "data/orders.csv"
    if not os.path.exists(path):
        print(f"فایل پیدا نشد: {path}")
        return

    orders = load_orders(path)
    if not orders:
        print("فایل خالی است یا سفارش معتبری ندارد.")
        return

    capacity = ask_int("ظرفیت کل منابع (W)", 10, min_val=0)
    criterion = pick_criterion()
    sort_algo = pick_sort_algo()

    t0 = time.perf_counter()
    sorted_orders = sort_orders(orders, criterion=criterion, algorithm=sort_algo)
    t_sort = time.perf_counter() - t0

    t1 = time.perf_counter()
    show_steps = len(orders) <= 30
    dp_res = knapsack_dp(sorted_orders, capacity, show_steps=show_steps)
    t_select = time.perf_counter() - t1

    greedy_res = greedy_select(sorted_orders, capacity, sort_algo=sort_algo)

    t2 = time.perf_counter()
    sched_mh = schedule_moore_hodgson(dp_res["selected"], sort_algo=sort_algo)
    t_sched = time.perf_counter() - t2

    sched_edf = schedule_by_deadline(dp_res["selected"], sort_algo=sort_algo)
    sched_arr = schedule_by_arrival(dp_res["selected"], sort_algo=sort_algo)

    body_text = build_body_text(
        orders, sorted_orders, criterion, sort_algo, capacity,
        dp_res, greedy_res, sched_mh, sched_edf, sched_arr,
    )

    t3 = time.perf_counter()
    comp = huffman_encode(body_text)
    save_compressed(comp["blob"], COMPRESSED_PATH)
    loaded = load_compressed(COMPRESSED_PATH)
    decode_ok = huffman_decode(loaded) == body_text
    t_comp = time.perf_counter() - t3

    order_seq = " -> ".join(row["order"].order_id for row in sched_mh["schedule"]) or "هیچ سفارشی انتخاب نشد"
    total_time = (t_sort + t_select + t_sched + t_comp) * 1000

    summary_lines = [
        "",
        "=== گزارش نهایی عملکرد مرکز ===",
        f"تعداد کل سفارش‌ها              : {len(orders)}",
        f"تعداد سفارش‌های انتخاب‌شده      : {len(dp_res['selected'])}",
        f"تعداد سفارش‌های انجام‌شده به‌موقع: {sched_mh['on_time_count']}",
        f"تعداد سفارش‌های دارای تأخیر    : {sched_mh['late_count']}",
        f"مجموع سود سفارش‌های انتخاب‌شده  : {dp_res['profit']}",
        f"مجموع منابع مصرف‌شده           : {dp_res['resource']} از {capacity}",
        f"ترتیب نهایی پردازش سفارش‌ها    : {order_seq}",
        f"حجم قبل از فشرده‌سازی          : {comp['original_bytes']} بایت ({comp['original_bytes'] * 8} بیت)",
        f"حجم بعد از فشرده‌سازی (داده)   : {comp['payload_bytes']} بایت ({comp['encoded_bits']} بیت) | کاهش بدون سربار: {comp['reduction_no_overhead']:.2f}%",
        f"حجم کل با سربار درخت          : {comp['total_bytes']} بایت (سربار={comp['overhead_bytes']} بایت) | کاهش واقعی: {comp['reduction_with_overhead']:.2f}%",
        f"صحت بازسازی از فایل فشرده      : {'تأیید شد' if decode_ok else 'خطا'}",
        f"زمان اجرا (میلی‌ثانیه)         : مرتب‌سازی={t_sort*1000:.3f} | انتخاب={t_select*1000:.3f} | زمان‌بندی={t_sched*1000:.3f} | فشرده‌سازی={t_comp*1000:.3f} | کل={total_time:.3f}",
    ]
    summary_text = "\n".join(summary_lines)
    full_report = body_text + "\n" + summary_text

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(full_report)

    if len(orders) <= 30:
        print("\n" + full_report)
    else:
        print(summary_text)
        print(f"\n(جزئیات کامل {len(orders)} سفارش در فایل {REPORT_PATH} ذخیره شد.)")

    print(f"\nفایل گزارش  : {REPORT_PATH}")
    print(f"فایل فشرده  : {COMPRESSED_PATH}")


def run_pdf_examples():
    print("\n--- مثال قسمت ۲ (فایل پروژه، W=8) ---")
    ex2 = [
        Order("A", 0, 1, 1, 1, 2, 12, "T"),
        Order("B", 0, 1, 1, 1, 3, 18, "T"),
        Order("C", 0, 1, 1, 1, 4, 25, "T"),
        Order("D", 0, 1, 1, 1, 5, 30, "T"),
        Order("E", 0, 1, 1, 1, 1, 7, "T"),
        Order("F", 0, 1, 1, 1, 3, 20, "T"),
    ]
    d2 = knapsack_dp(ex2, 8, show_steps=True)
    g2 = greedy_select(ex2, 8, show_steps=True)
    print(f"DP    : {[o.order_id for o in d2['selected']]} | profit={d2['profit']} | res={d2['resource']}")
    print(f"Greedy: {[o.order_id for o in g2['selected']]} | profit={g2['profit']} | res={g2['resource']}")

    print("\n--- مثال نقض برای روش حریصانه (W=6) ---")
    ce = [
        Order("X1", 0, 1, 1, 1, 2, 14, "T"),
        Order("X2", 0, 1, 1, 1, 3, 18, "T"),
        Order("X3", 0, 1, 1, 1, 4, 23, "T"),
    ]
    dc = knapsack_dp(ce, 6)
    gc = greedy_select(ce, 6)
    print(f"DP    : {[o.order_id for o in dc['selected']]} | profit={dc['profit']} | res={dc['resource']}")
    print(f"Greedy: {[o.order_id for o in gc['selected']]} | profit={gc['profit']} | res={gc['resource']}")

    print("\n--- مثال قسمت ۳ (فایل پروژه) ---")
    ex3 = [
        Order("A", 0, 1, 4, 8, 1, 1, "T"),
        Order("B", 1, 1, 2, 5, 1, 1, "T"),
        Order("C", 2, 1, 3, 10, 1, 1, "T"),
        Order("D", 3, 1, 1, 4, 1, 1, "T"),
        Order("E", 4, 1, 5, 12, 1, 1, "T"),
        Order("F", 5, 1, 2, 7, 1, 1, "T"),
    ]
    print("Moore-Hodgson:")
    print(format_schedule(schedule_moore_hodgson(ex3)))
    print("EDF (مهلت نزدیک‌تر):")
    print(format_schedule(schedule_by_deadline(ex3)))
    print("Arrival (ترتیب ورود):")
    print(format_schedule(schedule_by_arrival(ex3)))

    print("\n--- مثال قسمت ۴ (فایل پروژه) ---")
    sample = "AAAAAAAABBBBBCCDDDE"
    comp = huffman_encode(sample)
    print(f"رشته: {sample}")
    print(f"فراوانی: {comp['freqs']}")
    print(f"کدها: {comp['codes']}")
    print(
        f"اصل={comp['original_bytes']}B | داده={comp['encoded_bits']}bit ({comp['payload_bytes']}B) | "
        f"سربار={comp['overhead_bytes']}B | کل={comp['total_bytes']}B"
    )
    print(
        f"کاهش بدون سربار={comp['reduction_no_overhead']:.2f}% | "
        f"کاهش با سربار={comp['reduction_with_overhead']:.2f}% | "
        f"بازسازی درست={huffman_decode(comp['blob']) == sample}"
    )


def create_random_file():
    n = ask_int("تعداد سفارش‌های تصادفی", 100, min_val=1)
    path = input("مسیر ذخیره [پیش‌فرض data/orders_random.csv]: ").strip() or "data/orders_random.csv"
    out_dir = os.path.dirname(path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    orders = generate_orders(n, seed=42)
    save_orders(orders, path)
    print(f"{n} سفارش در {path} ذخیره شد.")


def compare_stage1_stage2():
    path = input("مسیر فایل ورودی [پیش‌فرض data/orders.csv]: ").strip() or "data/orders.csv"
    if not os.path.exists(path):
        print(f"فایل پیدا نشد: {path}")
        return
    orders = load_orders(path)
    if not orders:
        print("فایل خالی است.")
        return

    capacity = ask_int("ظرفیت کل منابع (W)", 10, min_val=0)
    criterion = pick_criterion()

    # مرحله اول (پیاده‌سازی دستی)
    t = time.perf_counter()
    s1_sorted = sort_orders(orders, criterion=criterion, algorithm="merge")
    t1_sort = (time.perf_counter() - t) * 1000

    t = time.perf_counter()
    s1_sel = knapsack_dp(s1_sorted, capacity)
    t1_sel = (time.perf_counter() - t) * 1000

    t = time.perf_counter()
    s1_sched = schedule_moore_hodgson(s1_sel["selected"])
    t1_sched = (time.perf_counter() - t) * 1000

    text = "\n".join(str(o) for o in s1_sorted)
    t = time.perf_counter()
    s1_comp = huffman_encode(text)
    s1_ok = huffman_decode(s1_comp["blob"]) == text
    t1_comp = (time.perf_counter() - t) * 1000

    # مرحله دوم (کتابخانه‌های آماده)
    t = time.perf_counter()
    s2_sorted = s2.sort_orders_builtin(orders, criterion=criterion)
    t2_sort = (time.perf_counter() - t) * 1000

    t = time.perf_counter()
    s2_sel = s2.knapsack_builtin(s2_sorted, capacity)
    t2_sel = (time.perf_counter() - t) * 1000

    t = time.perf_counter()
    s2_sched = s2.schedule_moore_hodgson_builtin(s2_sel["selected"])
    t2_sched = (time.perf_counter() - t) * 1000

    t = time.perf_counter()
    s2_comp = s2.compress_builtin(text)
    s2_ok = s2.decompress_builtin(s2_comp["blob"]) == text
    t2_comp = (time.perf_counter() - t) * 1000

    t1_all = t1_sort + t1_sel + t1_sched + t1_comp
    t2_all = t2_sort + t2_sel + t2_sched + t2_comp

    print(f"\n=== مقایسه مرحله ۱ (دستی) و مرحله ۲ (آماده) روی {len(orders)} سفارش ===")
    print(f"{'بخش':<14} | {'مرحله ۱ (ms)':>13} | {'مرحله ۲ (ms)':>13} | {'نسبت سرعت':>10}")
    print("-" * 58)
    for label, a, b in [
        ("مرتب‌سازی", t1_sort, t2_sort),
        ("انتخاب (DP)", t1_sel, t2_sel),
        ("زمان‌بندی", t1_sched, t2_sched),
        ("فشرده‌سازی", t1_comp, t2_comp),
        ("مجموع", t1_all, t2_all),
    ]:
        ratio = a / b if b > 0 else 0
        print(f"{label:<14} | {a:>13.3f} | {b:>13.3f} | {ratio:>9.2f}x")

    same_profit = s1_sel["profit"] == s2_sel["profit"]
    same_ontime = s1_sched["on_time_count"] == s2_sched["on_time_count"]
    print(f"\nتطابق سود DP: {same_profit} ({s1_sel['profit']} vs {s2_sel['profit']})")
    print(f"تطابق تعداد به‌موقع: {same_ontime} ({s1_sched['on_time_count']} vs {s2_sched['on_time_count']})")
    print(f"حجم فشرده -> هافمن دستی: {s1_comp['total_bytes']}B (بازسازی={s1_ok}) | zlib: {s2_comp['total_bytes']}B (بازسازی={s2_ok})")


def run_benchmark_menu():
    try:
        from benchmark import run_all_benchmarks
    except ImportError:
        print("فایل benchmark.py هنوز تکمیل نشده است.")
        return
    run_all_benchmarks()


def main():
    while True:
        print("\n==============================")
        print("سامانه پردازش و توزیع سفارش‌ها")
        print("==============================")
        print("1. اجرای کامل سامانه روی فایل سفارش‌ها")
        print("2. اجرای مثال‌های فایل پروژه")
        print("3. ساخت فایل سفارش تصادفی جدید")
        print("4. مقایسه مرحله اول (دستی) و مرحله دوم (کتابخانه‌ای)")
        print("5. اجرای بنچمارک (۱۰۰ تا ۱۰۰,۰۰۰) و رسم نمودارها")
        print("0. خروج")

        choice = input("انتخاب: ").strip()
        if choice == "1":
            run_pipeline()
        elif choice == "2":
            run_pdf_examples()
        elif choice == "3":
            create_random_file()
        elif choice == "4":
            compare_stage1_stage2()
        elif choice == "5":
            run_benchmark_menu()
        elif choice == "0":
            print("خروج.")
            break
        else:
            print("گزینه نامعتبر است.")


if __name__ == "__main__":
    main()