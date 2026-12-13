"""Cloud performance: embedding throughput on the EC2 instance for 1..N worker
threads and several batch sizes (the embedding step dominates cache overhead)."""
import os
import time

import pandas as pd

from _common import environment_info, save_json, setup
from semcache.embedder import make_embedder

cfg, P = setup()
s = pd.read_parquet(P["processed"] / "stream_test.parquet")
texts = s.text.sample(n=min(2000, len(s)), random_state=cfg["seed"]).tolist()
emb = make_embedder(cfg)
rows = []
try:
    import torch
    threads = sorted({1, 2, os.cpu_count() or 1})
except ImportError:
    torch, threads = None, [1]
for th in threads:
    if torch:
        torch.set_num_threads(th)
    for bs in (1, 32, 256):
        emb.batch_size = bs
        emb.encode(texts[:64])
        t0 = time.perf_counter()
        emb.encode(texts)
        sec = time.perf_counter() - t0
        rows.append({"threads": th, "batch_size": bs, "n": len(texts), "seconds": sec, "queries_per_second": len(texts) / sec})
        print(rows[-1])
pd.DataFrame(rows).to_csv(P["results"] / "scaling_embedding.csv", index=False)
save_json({"env": environment_info(cfg), "rows": rows}, P["results"] / "scaling_embedding.json")
