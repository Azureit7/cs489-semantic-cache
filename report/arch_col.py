"""Column-width (IEEE single column) version of the architecture diagram."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.family"] = "DejaVu Sans"
fig, ax = plt.subplots(figsize=(3.5, 4.6))
fig.subplots_adjust(0, 0, 1, 1)
ax.set_xlim(0, 70); ax.set_ylim(0, 92); ax.axis("off")
ORANGE, GREEN, BLUE, GREY, RED = "#C45A00", "#3F8624", "#2a6fdb", "#5f6b7a", "#C7254E"

def box(x, y, w, h, title, lines=(), color=GREY, fill="white", lw=0.9, ts=6.4, fs=5.6):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.8", lw=lw, ec=color, fc=fill))
    ax.text(x + w / 2, y + h - 1.2, title, ha="center", va="top", fontsize=ts, weight="bold", color=color)
    for i, l in enumerate(lines):
        ax.text(x + w / 2, y + h - 4.3 - i * 2.55, l, ha="center", va="top", fontsize=fs, color="#1b1f24")

def arrow(p, q, color="#1b1f24", style="-|>"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=7, lw=0.9, color=color))

def label(x, y, t, color, ha="left"):
    ax.text(x, y, t, fontsize=5.2, ha=ha, va="center", color=color)

box(1, 81, 31, 10, "Users / live demo", ["web browser, HTTP :8000"])
box(38, 81, 31, 10, "Hugging Face Hub", ["QQP dataset, MiniLM model"])
ax.add_patch(FancyBboxPatch((0.6, 0.8), 68.8, 75.5, boxstyle="round,pad=0.2,rounding_size=1", lw=0.8, ec=BLUE, fc="#f5f9ff", ls="--"))
ax.text(2.5, 4.5, "AWS cloud\nregion eu-north-1\n(Stockholm)", fontsize=6, color=BLUE, weight="bold", va="center")
ax.add_patch(FancyBboxPatch((3, 37), 64, 35, boxstyle="round,pad=0.2,rounding_size=0.8", lw=1.2, ec=ORANGE, fc="#fff8f2"))
box(5, 49, 29, 18, "Prototype API", ["FastAPI service", "1. embed (MiniLM)", "2. FAISS nearest", "3. sim ≥ τ → cached", "    else → Bedrock"], color=ORANGE)
box(36, 49, 29, 18, "Batch pipeline", ["clean, cluster, split", "embed query streams", "Bedrock benchmark", "τ sweep, calibration,", "replay, cost model"], color=ORANGE)
ax.text(35, 46.5, "Amazon EC2 · m7i-flex.large (2 vCPU, 8 GiB)", ha="center", va="top", fontsize=6.2, weight="bold", color=ORANGE)
ax.text(35, 42.6, "IAM role: own S3 bucket + Bedrock invoke only", ha="center", va="top", fontsize=5.2, color=RED)
box(3, 12, 29, 15.5, "Amazon Bedrock", ["Amazon Nova Micro", "EU inference profile", "Converse API"], color=GREEN)
box(38, 6, 29, 21.5, "Amazon S3 (private)", ["raw/  processed/", "embeddings/  results/", "logs/  cache-snapshots/", "SSE-S3 encrypted"], color=GREEN)

arrow((12, 81), (12, 67.3)); label(12.8, 78.8, "question", "#1b1f24")
arrow((24, 67.3), (24, 81), color=GREY); label(24.8, 78.8, "answer", GREY)
arrow((53, 81), (53, 67.3), color=GREY); label(53.8, 78.8, "download once", GREY)
arrow((11, 37), (11, 27.7), color=GREEN); label(11.8, 32.3, "prompt\n(miss)", GREEN)
arrow((24, 27.7), (24, 37), color=GREEN); label(24.8, 32.3, "answer,\ntokens", GREEN)
arrow((52, 37), (52, 27.7), color=GREEN, style="<|-|>"); label(52.8, 32.3, "data, results,\nlogs, snapshots", GREEN)
fig.savefig(__file__.rsplit("/",1)[0] + "/fig1_architecture_column.png", dpi=300)
