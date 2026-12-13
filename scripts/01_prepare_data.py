"""Download Quora Question Pairs, upload the raw copy to S3, clean it, build
duplicate clusters, split by cluster and create the evaluation streams.

Usage:  python scripts/01_prepare_data.py            # downloads GLUE/QQP from Hugging Face
        python scripts/01_prepare_data.py --csv f.csv  # or a local CSV with question1,question2,is_duplicate
"""
import argparse

import numpy as np
import pandas as pd

from _common import environment_info, save_json, setup
from semcache import storage
from semcache.normalize import normalize

ap = argparse.ArgumentParser()
ap.add_argument("--csv", help="local CSV (question1, question2, is_duplicate) instead of Hugging Face")
args = ap.parse_args()
cfg, P = setup()
rng = np.random.default_rng(cfg["seed"])
stats = {"env": environment_info(cfg)}

# ---------- 1. raw data ----------
if args.csv:
    raw = pd.read_csv(args.csv)
    source = args.csv
else:
    from datasets import load_dataset
    ds = load_dataset("nyu-mll/glue", "qqp")            # test split has no labels -> use train + validation
    raw = pd.concat([ds["train"].to_pandas(), ds["validation"].to_pandas()], ignore_index=True)
    raw = raw.rename(columns={"label": "is_duplicate"})
    source = "huggingface: nyu-mll/glue (qqp) train+validation"
raw = raw[["question1", "question2", "is_duplicate"]]
raw_path = P["raw"] / "qqp_raw.parquet"
raw.to_parquet(raw_path, index=False)
stats.update(source=source, raw_pairs=len(raw), raw_duplicate_pairs=int(raw.is_duplicate.sum()),
             raw_parquet_mb=raw_path.stat().st_size / 1e6, raw_text_mb=float(raw.question1.astype(str).str.len().sum() + raw.question2.astype(str).str.len().sum()) / 1e6)
storage.upload_dir(cfg, P["raw"], "raw")

# ---------- 2. cleaning ----------
df = raw.copy()
n0 = len(df)
df = df.dropna(subset=["question1", "question2"])
stats["dropped_missing"] = n0 - len(df)
for c in ("question1", "question2"):
    df[c] = df[c].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
n1 = len(df)
df = df[(df.question1.str.len() >= 3) & (df.question2.str.len() >= 3)]
stats["dropped_too_short"] = n1 - len(df)
n2 = len(df)
df = df.drop_duplicates(subset=["question1", "question2"])
stats["dropped_duplicate_rows"] = n2 - len(df)
df = df[df.is_duplicate.isin([0, 1])].reset_index(drop=True)
stats["clean_pairs"] = len(df)

# ---------- 3. question table + duplicate clusters (union-find) ----------
texts = pd.unique(pd.concat([df.question1, df.question2], ignore_index=True))
qid = {t: i for i, t in enumerate(texts)}
parent = np.arange(len(texts))


def find(x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra


dups = df[df.is_duplicate == 1]
for a, b in zip(dups.question1.map(qid), dups.question2.map(qid)):
    union(a, b)
# identical text after normalisation = same question
norm = [normalize(t) for t in texts]
first = {}
for i, n in enumerate(norm):
    if n in first:
        union(first[n], i)
    else:
        first[n] = i
cluster = np.array([find(i) for i in range(len(texts))])
q = pd.DataFrame({"qid": np.arange(len(texts)), "text": texts, "norm": norm, "cluster": cluster})
sizes = q.groupby("cluster").size()
stats.update(unique_questions=len(q), clusters=int(len(sizes)),
             singleton_clusters=int((sizes == 1).sum()), largest_cluster=int(sizes.max()),
             mean_question_words=float(q.text.str.split().str.len().mean()))

# ---------- 4. split by cluster (no question shared between splits) ----------
cl = sizes.index.to_numpy().copy()
rng.shuffle(cl)
cut = int(len(cl) * cfg["split_fractions"][0])
split_of = {c: "val" for c in cl[:cut]} | {c: "test" for c in cl[cut:]}
q["split"] = q.cluster.map(split_of)
q.to_parquet(P["processed"] / "questions.parquet", index=False)


# ---------- 5. streams: sample whole clusters, then shuffle arrival order ----------
def make_stream(split, max_n):
    sub = q[q.split == split]
    order = np.array(sub.cluster.unique()).copy()
    rng.shuffle(order)
    sz = sub.groupby("cluster").size()
    cum = np.cumsum(sz.loc[order].to_numpy())
    keep = set(order[: int(np.searchsorted(cum, max_n, side="right"))])
    s = sub[sub.cluster.isin(keep)].sample(frac=1.0, random_state=cfg["seed"]).reset_index(drop=True)
    s.to_parquet(P["processed"] / f"stream_{split}.parquet", index=False)
    return {"queries": len(s), "clusters": len(keep),
            "queries_in_multi_question_clusters": int(s.cluster.map(s.cluster.value_counts()).gt(1).sum())}


stats["stream_val"] = make_stream("val", cfg["max_stream_val"])
stats["stream_test"] = make_stream("test", cfg["max_stream_test"])
save_json(stats, P["processed"] / "preprocessing_stats.json")
storage.upload_dir(cfg, P["processed"], "processed")
print(stats)
