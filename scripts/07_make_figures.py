"""Figures and LaTeX/Markdown-ready tables for the report, from results/."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from _common import load_json, setup  # noqa: E402
from semcache import storage  # noqa: E402

cfg, P = setup()
R, F = P["results"], P["figures"]
plt.rcParams.update({"font.size": 7.5, "figure.dpi": 200, "savefig.bbox": "tight"})
BLUE, ORANGE, GREY, GREEN = "#2a6fdb", "#e8710a", "#8a8a8a", "#1e8e3e"
calib = load_json(R / "calibration.json")

# Fig 2: threshold trade-off on the test stream
sw = pd.read_csv(R / "sweep_test_costed.csv")
fig, ax = plt.subplots(figsize=(3.5, 2.5))
ax.plot(sw.threshold, sw.hit_rate * 100, color=BLUE, label="Hit rate (%)")
ax.plot(sw.threshold, sw.error_rate * 100, color=ORANGE, label="Wrong-answer rate (%)")
ax.plot(sw.threshold, sw.cost_saved_pct, color=GREEN, ls="--", label="Cost saved (%)")
for t, name in ((cfg["fixed_threshold"], "fixed"), (calib["calibrated_threshold"], "calibrated")):
    ax.axvline(t, color=GREY, lw=0.8, ls=":")
    ax.text(t, ax.get_ylim()[1] * 0.97, f" {name}\n τ={t}", fontsize=6, va="top")
ax.set_xlabel("Similarity threshold τ (cosine)")
ax.set_ylabel("Percent of requests")
ax.legend(frameon=False, fontsize=6, loc="center left")
ax.grid(alpha=0.3)
fig.savefig(F / "fig2_threshold_tradeoff.png")

# Fig 3: baseline vs proposed bars
t = pd.read_csv(R / "comparison_test.csv")
fig, axes = plt.subplots(1, 3, figsize=(6.8, 2.4))
short = ["No cache", "Exact", "Fixed τ", "Calibrated τ"]
for ax, col, lab, mul in ((axes[0], "hit_rate", "Hit rate (%)", 100), (axes[1], "error_rate", "Wrong-answer rate (%)", 100),
                          (axes[2], "cost_per_1k_requests_usd", "Cost per 1k requests ($)", 1)):
    ax.bar(short, t[col] * mul, color=[GREY, GREY, ORANGE, BLUE])
    ax.set_title(lab, fontsize=8)
    ax.tick_params(axis="x", labelrotation=30, labelsize=7)
    ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(F / "fig3_baseline_vs_proposed.png")

# Fig 3 (report) / fig4, fig5 (slides): cloud performance
sc = pd.read_csv(R / "scaling_embedding.csv") if (R / "scaling_embedding.csv").exists() else None
lt = pd.read_csv(R / "load_test.csv") if (R / "load_test.csv").exists() else None
if sc is not None or lt is not None:
    fig, axes = plt.subplots(1, 2, figsize=(3.5, 1.9))
    if sc is not None:
        for bs, g in sc.groupby("batch_size"):
            axes[0].plot(g.threads, g.queries_per_second, marker="o", ms=3, label=f"batch {bs}")
        axes[0].set_xlabel("Threads (vCPUs)")
        axes[0].set_ylabel("Embeddings / s")
        axes[0].set_xticks(sorted(sc.threads.unique()))
        axes[0].legend(frameon=False, fontsize=5.5)
        axes[0].set_title("(a) embedding throughput", fontsize=6.5)
    if lt is not None:
        axes[1].plot(lt.concurrency, lt.throughput_rps, marker="o", ms=3, color=BLUE)
        axes[1].set_xlabel("Concurrent clients")
        axes[1].set_ylabel("Requests / s")
        axes[1].set_xticks(lt.concurrency)
        axes[1].set_title("(b) API throughput (cache hits)", fontsize=6.5)
    for ax in axes:
        ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(F / "fig3_cloud_performance.png")

# Markdown tables to paste into the report
lines = ["| Approach | Threshold | Hit rate (%) | Wrong-answer rate (%) | Hit precision (%) | Mean latency (ms) | Cost per 1k req ($) | Cost saved (%) |",
         "|---|---|---|---|---|---|---|---|"]
for _, r in t.iterrows():
    lines.append(f"| {r.approach} | {'' if pd.isna(r.threshold) else r.threshold} | {r.hit_rate*100:.2f} | {r.error_rate*100:.2f} | "
                 f"{'' if pd.isna(r.hit_precision) else f'{r.hit_precision*100:.1f}'} | {r.mean_latency_ms:.0f} | "
                 f"{r.cost_per_1k_requests_usd:.5f} | {r.cost_saved_pct:.1f} |")
(R / "comparison_table.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
storage.upload_dir(cfg, R, "results")
