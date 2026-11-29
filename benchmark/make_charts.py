"""Draw the benchmark charts in the project's pink palette.

Run from the repo root:  python -m benchmark.make_charts
Reads benchmark/results.json (produced by python -m benchmark.runner).
"""

import json
import os
import random

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

PINK, ROSE, BLUSH, CREAM, PLUM, MAGENTA = (
    "#E75480", "#F7A8C4", "#FBD3E0", "#FFF5F8", "#7B2D4E", "#C2185B")
OUT = "benchmark/figures/"


def style(ax):
    ax.set_facecolor(CREAM)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(PLUM)
    ax.tick_params(colors=PLUM)
    ax.grid(True, color=BLUSH, linewidth=0.8)
    ax.set_axisbelow(True)


def line_chart(data, kind, title, index_label):
    sizes = data["sizes"]
    brute = [value * 1e6 for value in data[kind]["brute"]]
    index = [value * 1e6 for value in data[kind]["index"]]
    fig, ax = plt.subplots(figsize=(8, 4.8), facecolor=CREAM)
    style(ax)
    ax.plot(sizes, brute, marker="o", color=PINK, linewidth=2.4,
            label="Brute force (full scan)")
    ax.plot(sizes, index, marker="s", color=MAGENTA, linewidth=2.4,
            label=index_label)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(sizes)
    ax.set_xticklabels([format(n, ",") for n in sizes])
    ax.set_xlabel("Rows loaded (n)", color=PLUM)
    ax.set_ylabel("Microseconds per query (log)", color=PLUM)
    ax.set_title(title, color=PLUM, fontsize=14, pad=12)
    ax.legend(frameon=False, labelcolor=PLUM)
    for x, y in zip(sizes, brute):
        ax.annotate(format(y, ",.0f"), (x, y), textcoords="offset points",
                    xytext=(0, 9), ha="center", fontsize=8, color=PINK)
    for x, y in zip(sizes, index):
        ax.annotate(format(y, ",.1f"), (x, y), textcoords="offset points",
                    xytext=(0, -15), ha="center", fontsize=8, color=MAGENTA)
    fig.tight_layout()
    fig.savefig(OUT + kind + ".png", dpi=160, facecolor=CREAM)
    plt.close(fig)


def overview_chart(data):
    """The three time charts side by side, for the report."""
    kinds = (("exact", "Exact code (hash)"),
             ("range", "Range (BST)"),
             ("prefix", "Autocomplete (trie)"))
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.5), facecolor=CREAM)
    for ax, (kind, label) in zip(axes, kinds):
        style(ax)
        brute = [value * 1e6 for value in data[kind]["brute"]]
        index = [value * 1e6 for value in data[kind]["index"]]
        ax.plot(data["sizes"], brute, marker="o", color=PINK, linewidth=2,
                label="Brute force")
        ax.plot(data["sizes"], index, marker="s", color=MAGENTA, linewidth=2,
                label=label)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(data["sizes"])
        ax.set_xticklabels([format(n, ",") for n in data["sizes"]], fontsize=7)
        ax.set_title(label, color=PLUM, fontsize=10)
        ax.set_xlabel("n", color=PLUM, fontsize=8)
        ax.set_ylabel("us per query", color=PLUM, fontsize=8)
        ax.legend(frameon=False, labelcolor=PLUM, fontsize=7)
    fig.tight_layout()
    fig.savefig(OUT + "overview.png", dpi=160, facecolor=CREAM)
    plt.close(fig)


def speedup_chart(data):
    kinds = (("exact", "Exact code\n(hash table)"),
             ("range", "Code range\n(BST)"),
             ("prefix", "Autocomplete\n(trie)"))
    values = [data[k]["brute"][-1] / data[k]["index"][-1] for k, _ in kinds]
    fig, ax = plt.subplots(figsize=(8, 4.6), facecolor=CREAM)
    style(ax)
    bars = ax.bar([label for _, label in kinds], values,
                  color=[PINK, ROSE, MAGENTA], edgecolor=PLUM, linewidth=0.8)
    ax.set_yscale("log")
    ax.set_ylabel("Speedup vs brute force (x, log)", color=PLUM)
    ax.set_title("Full catalog: how many times faster is the index?",
                 color=PLUM, fontsize=14, pad=12)
    for rect, value in zip(bars, values):
        ax.text(rect.get_x() + rect.get_width() / 2, value * 1.18,
                format(value, ",.0f") + "x", ha="center", color=PLUM,
                fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT + "speedup_full.png", dpi=160, facecolor=CREAM)
    plt.close(fig)


def memory_chart(data):
    names = ("records", "hash", "bst", "trie")
    pretty = ("DynamicArray\n(records)", "Hash table", "BST", "Trie")
    values = [data["memory"][name][-1] / (1024 * 1024) for name in names]
    fig, ax = plt.subplots(figsize=(8, 4.6), facecolor=CREAM)
    style(ax)
    bars = ax.bar(pretty, values, color=[ROSE, PINK, MAGENTA, BLUSH],
                  edgecolor=PLUM, linewidth=0.8)
    ax.set_ylabel("Peak memory (MB)", color=PLUM)
    ax.set_title("Memory of each structure (full catalog)",
                 color=PLUM, fontsize=14, pad=12)
    for rect, value in zip(bars, values):
        ax.text(rect.get_x() + rect.get_width() / 2, value + 0.4,
                format(value, ".1f") + " MB", ha="center", color=PLUM, fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT + "memory.png", dpi=160, facecolor=CREAM)
    plt.close(fig)


def bst_height_chart():
    from module_a_storage_indexes.records import load_catalog
    from module_a_storage_indexes.bst import BST

    records = load_catalog("data_source/CPdescarga.txt", limit=3000)
    sorted_tree = BST()
    for i in range(len(records)):
        sorted_tree.insert(int(records[i].postal_code), i)
    shuffled = BST()
    order = list(range(len(records)))
    random.Random(42).shuffle(order)
    for i in order:
        shuffled.insert(int(records[i].postal_code), i)

    values = [sorted_tree.height(), shuffled.height()]
    fig, ax = plt.subplots(figsize=(7, 4.4), facecolor=CREAM)
    style(ax)
    bars = ax.bar(["Sorted input\n(the file order)", "Shuffled input\n(seeded)"],
                  values, color=[PINK, ROSE], edgecolor=PLUM, linewidth=0.8)
    ax.set_ylabel("Tree height (levels)", color=PLUM)
    ax.set_title("Why a plain BST needs shuffled input (n = 3,000)",
                 color=PLUM, fontsize=14, pad=12)
    for rect, value in zip(bars, values):
        ax.text(rect.get_x() + rect.get_width() / 2, value + 1,
                str(value), ha="center", color=PLUM, fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(OUT + "bst_height.png", dpi=160, facecolor=CREAM)
    plt.close(fig)


def main():
    os.makedirs(OUT, exist_ok=True)
    with open("benchmark/results.json", encoding="utf-8") as handle:
        data = json.load(handle)
    overview_chart(data)
    line_chart(data, "exact", "Exact lookup by postal code", "Hash table")
    line_chart(data, "range", "Range query (97000-97299 style)", "BST")
    line_chart(data, "prefix", "Autocomplete by neighborhood prefix", "Trie")
    speedup_chart(data)
    memory_chart(data)
    bst_height_chart()
    print("charts saved to", OUT)


if __name__ == "__main__":
    main()
