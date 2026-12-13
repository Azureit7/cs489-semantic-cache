import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.family"] = "DejaVu Sans"
fig, ax = plt.subplots(figsize=(12, 7.5))
ax.set_xlim(0, 120); ax.set_ylim(0, 75); ax.axis("off")
ORANGE, GREEN, BLUE, GREY, RED = "#C45A00", "#3F8624", "#2a6fdb", "#5f6b7a", "#C7254E"

def box(x, y, w, h, title, lines=(), color=GREY, fill="white", lw=1.6, tsize=9.5, fs=8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", lw=lw, ec=color, fc=fill))
    ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=tsize, weight="bold", color=color)
    for i, l in enumerate(lines):
        ax.text(x + w / 2, y + h - 5.2 - i * 2.7, l, ha="center", va="top", fontsize=fs, color="#1b1f24")

def arrow(p, q, color="#1b1f24", style="-|>"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=13, lw=1.5, color=color))

def label(x, y, t, color, ha="center"):
    ax.text(x, y, t, fontsize=7.6, ha=ha, va="center", color=color)

ax.add_patch(FancyBboxPatch((24, 2), 94, 71, boxstyle="round,pad=0.3,rounding_size=1.5", lw=1.2, ec=BLUE, fc="#f5f9ff", ls="--"))
ax.text(25.5, 71.8, "AWS Cloud  ·  region eu-north-1 (Stockholm)", fontsize=10, color=BLUE, weight="bold", va="top")

box(1, 47, 19, 15, "Users / demo", ["Web browser", "HTTP port 8000", "(team IPs only)"])
box(1, 20, 19, 19, "Hugging Face Hub", ["Quora Question Pairs", "(GLUE QQP)", "all-MiniLM-L6-v2", "model", "(downloaded once)"])

ax.add_patch(FancyBboxPatch((28, 20), 58, 48, boxstyle="round,pad=0.3,rounding_size=1.2", lw=2, ec=ORANGE, fc="#fff8f2"))
ax.text(57, 66.8, "Amazon EC2  ·  m7i-flex.large (2 vCPU, 8 GiB)  ·  Ubuntu 24.04", ha="center", fontsize=9.5, weight="bold", color=ORANGE, va="top")
ax.text(57, 63.6, "IAM role cs489-semcache-ec2-role: this S3 bucket + Bedrock invoke only, no stored keys", ha="center", fontsize=7.0, color=RED, va="top")
box(30, 34, 25, 26, "Prototype API (FastAPI)", ["1. embed question", "(MiniLM, 384-d)", "2. FAISS: nearest", "cached question", "3. similarity ≥ τ: cached", "answer, else call LLM"], color=ORANGE)
box(58, 34, 26, 26, "Batch pipeline (scripts)", ["01 clean, cluster, split", "02 embed query streams", "03 Bedrock benchmark", "04 sweep τ, calibrate,", "replay real cache", "05-06 scaling, load test", "07 tables + figures"], color=ORANGE)
box(30, 23, 54, 8, "Cost model", ["cost = Bedrock tokens × price + cache compute time × EC2 price per hour"], color=ORANGE, tsize=9, fs=7.3)

box(95, 38, 21, 22, "Amazon Bedrock", ["Amazon Nova Micro", "EU cross-region", "inference profile", "Converse API", "temperature 0"], color=GREEN)
box(30, 5, 86, 10, "Amazon S3 bucket cs489-semcache-<id>  (private, SSE-S3 encrypted)",
    ["raw/   processed/   embeddings/   results/   logs/   cache-snapshots/"], color=GREEN)

arrow((20, 57), (30, 54)); label(25.5, 60.5, "question", "#1b1f24")
arrow((30, 44), (20, 50), color=GREY); label(12, 44, "answer, hit/miss,\nsimilarity, latency", GREY)
arrow((20, 29), (28, 29), color=GREY)
arrow((86, 54), (95, 54), color=GREEN); label(90.5, 56.3, "prompt\n(on miss)", GREEN)
arrow((95, 44), (86, 44), color=GREEN); label(90.5, 41.3, "answer +\ntokens", GREEN)
arrow((71, 20), (71, 15.3), color=GREEN); label(72.5, 17.6, "data, vectors, results, logs", GREEN, ha="left")
arrow((42, 15.3), (42, 20), color=GREEN, style="<|-|>"); label(43.5, 17.6, "cache snapshots", GREEN, ha="left")
fig.savefig(__file__.rsplit("/",1)[0] + "/fig1_architecture.png", dpi=220, bbox_inches="tight")
