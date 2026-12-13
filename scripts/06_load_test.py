"""Load test of the deployed prototype API with 1, 2, 4, 8 concurrent clients.
Uses questions that are already cached, so it measures the cache service itself
and makes no LLM calls. Run it while app/server.py is running.

    python scripts/06_load_test.py --url http://localhost:8000
"""
import argparse
import concurrent.futures as cf
import time

import httpx
import numpy as np
import pandas as pd

from _common import environment_info, save_json, setup

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://localhost:8000")
ap.add_argument("--requests", type=int, default=400)
args = ap.parse_args()
cfg, P = setup()
qs = pd.read_csv(P["results"] / "llm_benchmark_calls.csv").question.tolist()
# the server preloads these questions at start-up, so every request below is a cache hit


def one(q):
    t0 = time.perf_counter()
    r = httpx.post(f"{args.url}/ask", json={"question": q}, timeout=60).json()
    return (time.perf_counter() - t0) * 1000, r["cache_hit"]


rows = []
for conc in (1, 2, 4, 8):
    batch = [qs[i % len(qs)] for i in range(args.requests)]
    t0 = time.perf_counter()
    with cf.ThreadPoolExecutor(conc) as ex:
        res = list(ex.map(one, batch))
    wall = time.perf_counter() - t0
    lat = np.array([r[0] for r in res])
    rows.append({"concurrency": conc, "requests": len(batch), "throughput_rps": len(batch) / wall,
                 "mean_ms": lat.mean(), "p95_ms": np.percentile(lat, 95), "hit_share": np.mean([r[1] for r in res])})
    print(rows[-1])
pd.DataFrame(rows).to_csv(P["results"] / "load_test.csv", index=False)
save_json({"env": environment_info(cfg), "url": args.url, "rows": rows}, P["results"] / "load_test.json")
