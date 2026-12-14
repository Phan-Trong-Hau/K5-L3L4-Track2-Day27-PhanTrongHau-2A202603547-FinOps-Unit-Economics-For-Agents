"""Bài 3 (tuỳ chọn): vẽ đường Pareto từ pareto.csv.

    python ex03_cascade_pareto/plot_pareto.py
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from _loader import load_impl

HERE = Path(__file__).resolve().parent
cascade = load_impl("ex03_cascade_pareto", "cascade")
GATE = 0.90

with open(HERE / "pareto.csv", encoding="utf-8") as f:
    rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
base = cascade.large_only(cascade.generate_eval_dataset())
best = cascade.choose_threshold(rows, GATE)

fig, ax = plt.subplots(figsize=(8, 5))
xs = [r["cost_per_resolved"] * 1000 for r in rows]
ys = [r["resolution_rate"] * 100 for r in rows]
ax.plot(xs, ys, "-o", color="#2b6cb0", label="Cascade Haiku → Sonnet")
for r, x, y in zip(rows, xs, ys):
    if r["threshold"] >= 0.3:
        ax.annotate(f"{r['threshold']:.1f}", (x, y), textcoords="offset points", xytext=(6, -10), fontsize=8)
ax.scatter([base["cost_per_resolved"] * 1000], [base["resolution_rate"] * 100], marker="s", s=70,
           color="#c05621", label="100% Sonnet", zorder=3)
ax.scatter([best["cost_per_resolved"] * 1000], [best["resolution_rate"] * 100], s=180, facecolors="none",
           edgecolors="#2f855a", linewidths=2, label=f"Chọn: ngưỡng {best['threshold']:.1f}", zorder=3)
ax.axhline(GATE * 100, color="#9b2c2c", ls="--", lw=1, label="Eval gate 90%")
ax.set_xlabel("Cost per resolved ticket (USD × 10⁻³)")
ax.set_ylabel("Resolution rate (%)")
ax.set_title("Router Pareto: cost vs resolution (nhãn = ngưỡng confidence)")
ax.grid(alpha=0.3)
ax.legend(loc="lower right")
fig.tight_layout()
fig.savefig(HERE / "pareto.png", dpi=150)
print(f"Đã ghi {HERE / 'pareto.png'}")
