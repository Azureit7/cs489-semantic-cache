"""Embed both streams on the EC2 instance and store vectors in S3."""
import time

import numpy as np
import pandas as pd

from _common import environment_info, save_json, setup
from semcache import storage
from semcache.embedder import make_embedder

cfg, P = setup()
emb = make_embedder(cfg)
info = {"env": environment_info(cfg), "model": emb.name, "dim": emb.dim}
for split in ("val", "test"):
    s = pd.read_parquet(P["processed"] / f"stream_{split}.parquet")
    t0 = time.perf_counter()
    X = emb.encode(s.text.tolist())
    sec = time.perf_counter() - t0
    np.save(P["embeddings"] / f"stream_{split}.npy", X)
    info[split] = {"n": len(s), "seconds": sec, "queries_per_second": len(s) / sec}
    print(split, info[split])
save_json(info, P["results"] / "embedding_job.json")
storage.upload_dir(cfg, P["embeddings"], "embeddings")
