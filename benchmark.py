import csv
import os
import time

from huffman import huffman_decode, huffman_encode
from models import generate_orders
from scheduling import (
    schedule_by_arrival,
    schedule_by_deadline,
    schedule_moore_hodgson,
)
from selection import greedy_select, knapsack_dp
from sorting import sort_orders
import stage2_builtin as s2

SIZES = [100, 1000, 10000, 50000, 100000]
INSERTION_LIMIT = 10000
FIXED_W = 50
CAP_SWEEP = [50, 200, 500, 1000, 2000]
CAP_SWEEP_N = 2000


def _try_import_plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except ImportError:
        return None


def _time_ms(fn):
    t0 = time.perf_counter()
    result = fn()
    return (time.perf_counter() - t0) * 1000, result


def _save_csv(rows, path="data/benchmark_results.csv"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["section", "mode", "algorithm", "n", "capacity", "time_ms", "extra"])
        writer.writerows(rows)


def _plot_series(ax, xs, ys, label, marker="o"):
    pts = [(x, y) for x, y in zip(xs, ys) if y is not None]
    if not pts:
        return
    ax.plot([p[0] for p in pts], [p[1] for p in pts], marker=marker, label=label)


def _generate_plots(plt, sort_res, sel_n, sel_w, sched_res, comp_res, total_res):
    os.makedirs("plots", exist_ok=True)

    # 1. Sorting on random data
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for algo, label in [
        ("insertion", "Insertion Sort"),
        ("merge", "Merge Sort"),
        ("quick", "Quick Sort"),
        ("builtin", "Python sorted()"),
    ]:
        _plot_series(axes[0], SIZES, sort_res["random"][algo], label)
    axes[0].set_title("Sorting - Random Data (Log Time)")
    axes[0].set_xlabel("Orders (n)")
    axes[0].set_ylabel("Time (ms)")
    axes[0].set_yscale("log")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    for algo, label in [
        ("merge", "Merge Sort"),
        ("quick", "Quick Sort"),
        ("builtin", "Python sorted()"),
    ]:
        _plot_series(axes[1], SIZES, sort_res["random"][algo], label)
    axes[1].set_title("Sorting - Fast Algorithms (Linear)")
    axes[1].set_xlabel("Orders (n)")
    axes[1].set_ylabel("Time (ms)")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    fig.tight_layout()
    fig.savefig("plots/sorting_random.png", dpi=150)
    plt.close(fig)

    # 2. Sorting on sorted & reversed data
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for ax, mode, title in [
        (axes[0], "sorted", "Sorting - Already Sorted (Log Time)"),
        (axes[1], "reversed", "Sorting - Reverse Sorted (Log Time)"),
    ]:
        for algo, label in [
            ("insertion", "Insertion Sort"),
            ("merge", "Merge Sort"),
            ("quick", "Quick Sort"),
            ("builtin", "Python sorted()"),
        ]:
            _plot_series(ax, SIZES, sort_res[mode][algo], label)
        ax.set_title(title)
        ax.set_xlabel("Orders (n)")
        ax.set_ylabel("Time (ms)")
        ax.set_yscale("log")
        ax.grid(True, alpha=0.3)
        ax.legend()

    fig.tight_layout()
    fig.savefig("plots/sorting_sorted_reversed.png", dpi=150)
    plt.close(fig)

    # 3. Selection: time vs n and time vs W
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for key, label in [
        ("dp", "DP 2D (Stage 1)"),
        ("dp_builtin", "DP 1D (Stage 2)"),
        ("greedy", "Greedy ratio"),
    ]:
        _plot_series(axes[0], SIZES, sel_n[key], label)
    axes[0].set_title(f"Selection vs n (W={FIXED_W})")
    axes[0].set_xlabel("Orders (n)")
    axes[0].set_ylabel("Time (ms)")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    for key, label in [
        ("dp", "DP 2D (Stage 1)"),
        ("dp_builtin", "DP 1D (Stage 2)"),
        ("greedy", "Greedy ratio"),
    ]:
        _plot_series(axes[1], CAP_SWEEP, sel_w[key], label)
    axes[1].set_title(f"Selection vs W (n={CAP_SWEEP_N})")
    axes[1].set_xlabel("Capacity (W)")
    axes[1].set_ylabel("Time (ms)")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    fig.tight_layout()
    fig.savefig("plots/selection_dp_vs_greedy.png", dpi=150)
    plt.close(fig)

    # 4. Scheduling
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for key, label in [
        ("moore", "Moore-Hodgson (Stage 1)"),
        ("edf", "EDF"),
        ("arrival", "Arrival (FCFS)"),
        ("moore_builtin", "Moore-Hodgson (Stage 2)"),
    ]:
        _plot_series(ax, SIZES, sched_res[key], label)
    ax.set_title("Scheduling Time vs n")
    ax.set_xlabel("Orders (n)")
    ax.set_ylabel("Time (ms)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig("plots/scheduling.png", dpi=150)
    plt.close(fig)

    # 5. Compression: time and size
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    _plot_series(axes[0], SIZES, comp_res["huff_ms"], "Huffman (Stage 1)")
    _plot_series(axes[0], SIZES, comp_res["zlib_ms"], "zlib (Stage 2)")
    axes[0].set_title("Compression Time vs n")
    axes[0].set_xlabel("Orders (n)")
    axes[0].set_ylabel("Time (ms)")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    _plot_series(axes[1], SIZES, comp_res["orig_kb"], "Original UTF-8")
    _plot_series(axes[1], SIZES, comp_res["huff_kb"], "Huffman (with overhead)")
    _plot_series(axes[1], SIZES, comp_res["zlib_kb"], "zlib")
    axes[1].set_title("Report Text Size Comparison")
    axes[1].set_xlabel("Orders (n)")
    axes[1].set_ylabel("Size (KB)")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    fig.tight_layout()
    fig.savefig("plots/compression.png", dpi=150)
    plt.close(fig)

    # 6. Total Stage 1 vs Stage 2
    fig, ax = plt.subplots(figsize=(7, 4.5))
    _plot_series(ax, SIZES, total_res["stage1"], "Stage 1 (Manual)")
    _plot_series(ax, SIZES, total_res["stage2"], "Stage 2 (Built-in)")
    ax.set_title("Full Pipeline: Stage 1 vs Stage 2")
    ax.set_xlabel("Orders (n)")
    ax.set_ylabel("Total Time (ms)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig("plots/stage1_vs_stage2.png", dpi=150)
    plt.close(fig)


def run_all_benchmarks():
    print("\n=== شروع بنچمارک (اندازه‌ها: 100 تا 100,000) ===")
    csv_rows = []
    datasets = {n: generate_orders(n, seed=100 + n) for n in SIZES}

    # --- Sorting ---
    sort_res = {
        mode: {algo: [] for algo in ("insertion", "merge", "quick", "builtin")}
        for mode in ("random", "sorted", "reversed")
    }
    print("\n[1/5] بنچمارک مرتب‌سازی (تصادفی / مرتب / معکوس)...")
    for n in SIZES:
        print(f"  n={n} ...", flush=True)
        rand_data = datasets[n]
        sorted_data = s2.sort_orders_builtin(rand_data, "combined")
        rev_data = list(reversed(sorted_data))

        for mode, arr in [("random", rand_data), ("sorted", sorted_data), ("reversed", rev_data)]:
            for algo in ("insertion", "merge", "quick", "builtin"):
                # روی داده بزرگ و نامرتب، مرتب‌سازی درجی خیلی کند می‌شود
                if algo == "insertion" and mode != "sorted" and n > INSERTION_LIMIT:
                    sort_res[mode][algo].append(None)
                    continue
                if algo == "builtin":
                    ms, _ = _time_ms(lambda a=arr: s2.sort_orders_builtin(a, "combined"))
                else:
                    ms, _ = _time_ms(lambda a=arr, al=algo: sort_orders(a, "combined", al))
                sort_res[mode][algo].append(ms)
                csv_rows.append(["sorting", mode, algo, n, "", f"{ms:.3f}", ""])

    print("\nخلاصه مرتب‌سازی (ms) - داده تصادفی:")
    print(f"{'n':>7} | {'insertion':>10} | {'merge':>10} | {'quick':>10} | {'sorted()':>10}")
    print("-" * 59)
    for i, n in enumerate(SIZES):
        ins = sort_res["random"]["insertion"][i]
        ins_s = f"{ins:.2f}" if ins is not None else "skipped"
        print(
            f"{n:>7} | {ins_s:>10} | {sort_res['random']['merge'][i]:>10.2f} | "
            f"{sort_res['random']['quick'][i]:>10.2f} | {sort_res['random']['builtin'][i]:>10.2f}"
        )

    print("\nخلاصه مرتب‌سازی (ms) - داده مرتب / معکوس:")
    print(f"{'n':>7} | {'ins(S)':>9} | {'mrg(S)':>9} | {'qck(S)':>9} | {'ins(R)':>9} | {'mrg(R)':>9} | {'qck(R)':>9}")
    print("-" * 74)
    for i, n in enumerate(SIZES):
        ir = sort_res["reversed"]["insertion"][i]
        ir_s = f"{ir:.2f}" if ir is not None else "skipped"
        print(
            f"{n:>7} | {sort_res['sorted']['insertion'][i]:>9.2f} | {sort_res['sorted']['merge'][i]:>9.2f} | "
            f"{sort_res['sorted']['quick'][i]:>9.2f} | {ir_s:>9} | {sort_res['reversed']['merge'][i]:>9.2f} | "
            f"{sort_res['reversed']['quick'][i]:>9.2f}"
        )

    # --- Selection ---
    print(f"\n[2/5] بنچمارک انتخاب سفارش‌ها (n متغیر با W={FIXED_W}، سپس W متغیر با n={CAP_SWEEP_N})...")
    sel_n = {"dp": [], "dp_builtin": [], "greedy": []}
    for n in SIZES:
        print(f"  n={n}, W={FIXED_W} ...", flush=True)
        arr = datasets[n]
        t_dp, r_dp = _time_ms(lambda a=arr: knapsack_dp(a, FIXED_W))
        t_dp2, r_dp2 = _time_ms(lambda a=arr: s2.knapsack_builtin(a, FIXED_W))
        t_gr, r_gr = _time_ms(lambda a=arr: greedy_select(a, FIXED_W))
        sel_n["dp"].append(t_dp)
        sel_n["dp_builtin"].append(t_dp2)
        sel_n["greedy"].append(t_gr)
        csv_rows.append(["selection_n", "random", "dp", n, FIXED_W, f"{t_dp:.3f}", r_dp["profit"]])
        csv_rows.append(["selection_n", "random", "dp_builtin", n, FIXED_W, f"{t_dp2:.3f}", r_dp2["profit"]])
        csv_rows.append(["selection_n", "random", "greedy", n, FIXED_W, f"{t_gr:.3f}", r_gr["profit"]])

    sel_w = {"dp": [], "dp_builtin": [], "greedy": []}
    base_arr = generate_orders(CAP_SWEEP_N, seed=999)
    print(f"\nمقایسه سود و زمان بر حسب ظرفیت (n={CAP_SWEEP_N}):")
    print(f"{'W':>5} | {'dp ms':>9} | {'dp2 ms':>9} | {'gr ms':>9} | {'DP profit':>10} | {'Gr profit':>10}")
    print("-" * 66)
    for w in CAP_SWEEP:
        t_dp, r_dp = _time_ms(lambda cap=w: knapsack_dp(base_arr, cap))
        t_dp2, r_dp2 = _time_ms(lambda cap=w: s2.knapsack_builtin(base_arr, cap))
        t_gr, r_gr = _time_ms(lambda cap=w: greedy_select(base_arr, cap))
        sel_w["dp"].append(t_dp)
        sel_w["dp_builtin"].append(t_dp2)
        sel_w["greedy"].append(t_gr)
        csv_rows.append(["selection_w", "random", "dp", CAP_SWEEP_N, w, f"{t_dp:.3f}", r_dp["profit"]])
        csv_rows.append(["selection_w", "random", "dp_builtin", CAP_SWEEP_N, w, f"{t_dp2:.3f}", r_dp2["profit"]])
        csv_rows.append(["selection_w", "random", "greedy", CAP_SWEEP_N, w, f"{t_gr:.3f}", r_gr["profit"]])
        print(f"{w:>5} | {t_dp:>9.2f} | {t_dp2:>9.2f} | {t_gr:>9.2f} | {r_dp['profit']:>10} | {r_gr['profit']:>10}")

    # --- Scheduling ---
    print("\n[3/5] بنچمارک زمان‌بندی...")
    sched_res = {"moore": [], "edf": [], "arrival": [], "moore_builtin": []}
    print(f"{'n':>7} | {'Moore ms':>9} | {'EDF ms':>9} | {'Arr ms':>9} | {'M2 ms':>9} | {'on_time (M/E/A)':>16}")
    print("-" * 74)
    for n in SIZES:
        arr = datasets[n]
        t_m, r_m = _time_ms(lambda a=arr: schedule_moore_hodgson(a))
        t_e, r_e = _time_ms(lambda a=arr: schedule_by_deadline(a))
        t_a, r_a = _time_ms(lambda a=arr: schedule_by_arrival(a))
        t_m2, _ = _time_ms(lambda a=arr: s2.schedule_moore_hodgson_builtin(a))
        sched_res["moore"].append(t_m)
        sched_res["edf"].append(t_e)
        sched_res["arrival"].append(t_a)
        sched_res["moore_builtin"].append(t_m2)
        csv_rows.append(["scheduling", "random", "moore", n, "", f"{t_m:.3f}", r_m["on_time_count"]])
        csv_rows.append(["scheduling", "random", "edf", n, "", f"{t_e:.3f}", r_e["on_time_count"]])
        csv_rows.append(["scheduling", "random", "arrival", n, "", f"{t_a:.3f}", r_a["on_time_count"]])
        csv_rows.append(["scheduling", "random", "moore_builtin", n, "", f"{t_m2:.3f}", ""])
        counts = f"{r_m['on_time_count']}/{r_e['on_time_count']}/{r_a['on_time_count']}"
        print(f"{n:>7} | {t_m:>9.2f} | {t_e:>9.2f} | {t_a:>9.2f} | {t_m2:>9.2f} | {counts:>16}")

    # --- Compression ---
    print("\n[4/5] بنچمارک فشرده‌سازی...")
    comp_res = {"huff_ms": [], "zlib_ms": [], "orig_kb": [], "huff_kb": [], "zlib_kb": []}
    print(f"{'n':>7} | {'Orig KB':>8} | {'Huff KB':>8} | {'zlib KB':>8} | {'Huff ms':>9} | {'zlib ms':>9}")
    print("-" * 64)
    for n in SIZES:
        text = "\n".join(str(o) for o in datasets[n])
        t_h, r_h = _time_ms(lambda t=text: huffman_encode(t))
        t_z, r_z = _time_ms(lambda t=text: s2.compress_builtin(t))
        if n <= 10000:
            assert huffman_decode(r_h["blob"]) == text
            assert s2.decompress_builtin(r_z["blob"]) == text
        orig_kb = r_h["original_bytes"] / 1024
        huff_kb = r_h["total_bytes"] / 1024
        zlib_kb = r_z["total_bytes"] / 1024
        comp_res["huff_ms"].append(t_h)
        comp_res["zlib_ms"].append(t_z)
        comp_res["orig_kb"].append(orig_kb)
        comp_res["huff_kb"].append(huff_kb)
        comp_res["zlib_kb"].append(zlib_kb)
        csv_rows.append(["compression", "orders", "huffman", n, "", f"{t_h:.3f}", f"{r_h['total_bytes']}B"])
        csv_rows.append(["compression", "orders", "zlib", n, "", f"{t_z:.3f}", f"{r_z['total_bytes']}B"])
        print(f"{n:>7} | {orig_kb:>8.1f} | {huff_kb:>8.1f} | {zlib_kb:>8.1f} | {t_h:>9.2f} | {t_z:>9.2f}")

    print("\nآزمایش توزیع‌های فراوانی مختلف (هافمن):")
    dist_tests = [
        ("PDF example", "AAAAAAAABBBBBCCDDDE"),
        ("Skewed 500", "A" * 350 + "B" * 80 + "C" * 40 + "D" * 20 + "E" * 10),
        ("Uniform 60", "".join(chr(33 + i) * 5 for i in range(60))),
        ("Single char", "AAAAAA"),
        ("Persian", "سلام سفارش اول ارسال شد"),
    ]
    for name, txt in dist_tests:
        r = huffman_encode(txt)
        ok = huffman_decode(r["blob"]) == txt
        print(
            f"  {name:<12} | orig={r['original_bytes']:>3}B | payload={r['payload_bytes']:>3}B | "
            f"ovh={r['overhead_bytes']:>3}B | total={r['total_bytes']:>3}B | "
            f"no_ovh={r['reduction_no_overhead']:>6.2f}% | with_ovh={r['reduction_with_overhead']:>6.2f}% | ok={ok}"
        )

    # --- Total Stage 1 vs Stage 2 ---
    print("\n[5/5] جمع زمان مرحله ۱ (دستی) در برابر مرحله ۲ (کتابخانه‌ای):")
    total_res = {"stage1": [], "stage2": []}
    print(f"{'n':>7} | {'Stage 1 (ms)':>13} | {'Stage 2 (ms)':>13} | {'Speedup':>9}")
    print("-" * 52)
    for i, n in enumerate(SIZES):
        s1_sum = sort_res["random"]["merge"][i] + sel_n["dp"][i] + sched_res["moore"][i] + comp_res["huff_ms"][i]
        s2_sum = sort_res["random"]["builtin"][i] + sel_n["dp_builtin"][i] + sched_res["moore_builtin"][i] + comp_res["zlib_ms"][i]
        total_res["stage1"].append(s1_sum)
        total_res["stage2"].append(s2_sum)
        ratio = s1_sum / s2_sum if s2_sum > 0 else 0
        csv_rows.append(["total", "random", "stage1", n, FIXED_W, f"{s1_sum:.3f}", ""])
        csv_rows.append(["total", "random", "stage2", n, FIXED_W, f"{s2_sum:.3f}", f"{ratio:.2f}x"])
        print(f"{n:>7} | {s1_sum:>13.2f} | {s2_sum:>13.2f} | {ratio:>8.2f}x")

    _save_csv(csv_rows)
    print("\nنتایج خام در data/benchmark_results.csv ذخیره شد.")

    plt = _try_import_plt()
    if plt is None:
        print("کتابخانه matplotlib نصب نیست؛ نمودارها رسم نشدند.")
        print("برای نصب بزن: pip3 install matplotlib")
        return

    _generate_plots(plt, sort_res, sel_n, sel_w, sched_res, comp_res, total_res)
    print("نمودارها در پوشه plots/ ذخیره شدند:")
    for fname in (
        "sorting_random.png",
        "sorting_sorted_reversed.png",
        "selection_dp_vs_greedy.png",
        "scheduling.png",
        "compression.png",
        "stage1_vs_stage2.png",
    ):
        print(f"  plots/{fname}")


if __name__ == "__main__":
    run_all_benchmarks()